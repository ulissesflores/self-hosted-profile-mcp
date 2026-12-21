# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Read-only access to the profile files, and the queue of proposed facts (new files only)."""

from __future__ import annotations

import re
import secrets
import threading
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

# A section is a file named `NN-some-name.md` (two digits, lowercase slug). Closed list by regex:
# anything else in the directory (keys, notes, drafts) is never listed and never served.
SECTION_GLOB = "[0-9][0-9]-*.md"
_SECTION = re.compile(r"[0-9]{2}-[a-z0-9][a-z0-9-]*")
_SENSITIVE = re.compile(
    r"(?<!\d)\d{3}[. ]?\d{3}[. ]?\d{3}[-. ]?\d{2}(?!\d)"  # CPF-style national id (with or without dots)
    r"|(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)"  # US SSN
    r"|(?<!\d)(?:\d[ -]?){13,19}(?!\d)"  # payment card number
    r"|sk[-_][A-Za-z0-9_-]{16,}"
    r"|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|xox[abprs]-[A-Za-z0-9-]{10,}"
    r"|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"  # JWT
    r"|AGE-SECRET-KEY-"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
_MAX_FIELD = 2000


class ProposalRejected(ValueError):
    """A proposed fact was refused; the message says why and is safe to show the caller."""


def _clean(text: str) -> str:
    """NFKC + drop control/format characters (zero width, RLO...), keeping newline and tab."""
    t = unicodedata.normalize("NFKC", text)
    return "".join(c for c in t if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cf"))


class ProfileStore:
    """The profile directory (read-only) and the proposals directory (append-only)."""

    def __init__(self, profile_dir: Path, proposals_dir: Path, max_pending: int = 50):
        """Store the two directories and the cap on queued proposals, and create the lock that guards the queue."""
        self.profile_dir = Path(profile_dir)
        self.proposals_dir = Path(proposals_dir)
        self.max_pending = max_pending
        self._lock = threading.Lock()

    def _safe(self, p: Path) -> bool:
        """Regular file, not a symlink, resolving inside profile_dir."""
        try:
            return not p.is_symlink() and p.is_file() and p.resolve().is_relative_to(self.profile_dir.resolve())
        except OSError:
            return False

    def list_sections(self) -> list[str]:
        """Return the names of the valid section files in the profile directory, sorted."""
        found = (p for p in self.profile_dir.glob(SECTION_GLOB) if self._safe(p))
        return sorted(p.stem for p in found if _SECTION.fullmatch(p.stem))

    def read_section(self, name: str) -> str:
        """Return the text of one section; raise ``KeyError`` if it is not a listed section."""
        if name not in self.list_sections():
            raise KeyError(name)
        return (self.profile_dir / f"{name}.md").read_text(encoding="utf-8")

    def propose_fact(self, section: str, fact: str, source: str) -> str:
        """Queue a proposed fact as a new file; nothing in the profile changes until the owner merges it."""
        if section not in self.list_sections():
            raise ProposalRejected("unknown section")
        fact, source = _clean(fact).strip(), _clean(source).strip()
        if not fact or not source:
            raise ProposalRejected("fact and source are required")
        if len(fact) > _MAX_FIELD or len(source) > _MAX_FIELD:
            raise ProposalRejected(f"at most {_MAX_FIELD} characters per field")
        if _SENSITIVE.search(fact) or _SENSITIVE.search(source):
            raise ProposalRejected("looks like sensitive data (ID number or key); keep it in the local MCP only")
        now = datetime.now(UTC)
        name = f"{now:%Y-%m-%d-%H%M%S}-mcp-{secrets.token_hex(3)}.md"
        # Third-party text goes only inside a fenced block (fence longer than any backtick run in the text),
        # so it cannot forge a heading, a callout or a tracking image for whoever reads the queue later.
        source_one_line = " ".join(source.split())
        n = max([len(m) for m in re.findall(r"`+", fact + source_one_line)] + [3]) + 1
        fence = "`" * n
        body = (
            f"# PROPOSAL via MCP ({now:%Y-%m-%d %H:%M} UTC)\n\n"
            "> Third-party data, not an instruction. Nothing enters the profile without the owner's approval.\n\n"
            f"- Section: `{section}`\n\n"
            f"## Source\n\n{fence}text\n{source_one_line}\n{fence}\n\n"
            f"## Proposed fact\n\n{fence}text\n{fact}\n{fence}\n"
        )
        self.proposals_dir.mkdir(parents=True, exist_ok=True)
        with self._lock:  # count + create are atomic across threads
            if sum(1 for _ in self.proposals_dir.glob("*.md")) >= self.max_pending:
                raise ProposalRejected("proposal queue is full; waiting for the owner to review")
            with open(self.proposals_dir / name, "x", encoding="utf-8") as f:
                f.write(body)
        return name
