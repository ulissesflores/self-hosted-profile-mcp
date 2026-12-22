# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Scan the repository's text files for personal data and check the git author address.

The scan looks for personal paths, e-mail addresses, public IPs, key material and work-note phrases, and checks
that the git author and committer are consistent.

What it does NOT cover (so do not read it as a clean bill of health): binary files (the two GIFs, images),
anything whose extension is not in TEXT, names or places a pattern cannot recognise, and which person the author
e-mail belongs to (only that it is one consistent, non-local address; set PROFILE_MCP_EXPECTED_AUTHOR to pin the
exact one). The release process adds a separate, private pattern guard on the tree and on the history.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", "dist"}
# Timestamp authorities sign with certificates that carry a contact e-mail; those files are never edited.
SKIP_PREFIXES = ("timestamps/",)
TEXT = {
    ".py",
    ".md",
    ".json",
    ".toml",
    ".yml",
    ".yaml",
    ".svg",
    ".html",
    ".conf",
    ".service",
    ".example",
    ".tape",
    ".txt",
    ".cff",
    ".in",
    "",
}
THIS = Path(__file__).resolve()
THIRD_PARTY = {"uv.lock"}  # metadata of other people's packages
# Synthetic fixtures that prove the server REFUSES such strings (fake secrets, a made-up /home/x path).
FIXTURES = {
    "test_core.py": {"private key", "token"},
    "test_core_review.py": {"private key", "token"},
    "test_local.py": {"home path"},
}


def _git(*args: str) -> str | None:
    """Run git in the repository and return its output, or None when git or the repository is unavailable."""
    if shutil.which("git") is None or not (ROOT / ".git").exists():
        return None
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def files():
    """Yield the text files to scan.

    These are the files git tracks, so an untracked scratch file cannot change what is scanned or the test count.
    Without git (an unpacked archive), every file under the folder is used.
    """
    listed = _git("ls-files", "-z")
    paths = [ROOT / n for n in listed.split("\0") if n] if listed is not None else sorted(ROOT.rglob("*"))
    for p in paths:
        rel = p.relative_to(ROOT)
        if (
            not p.is_file()
            or SKIP_DIRS & set(rel.parts)
            or p.resolve() == THIS
            or rel.as_posix().startswith(SKIP_PREFIXES)
        ):
            continue
        if p.suffix in TEXT:
            yield p


FILES = sorted(files())
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}")
OK_EMAIL_DOMAINS = {"example.com", "example.org", "example.net"}
GITHUB_COMMITTER = "noreply@github.com"  # committer of the merges GitHub makes on its own side
IPV4 = re.compile(r"(?<![\d.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?![\d.])")
OK_IPS = {"0.0.0.0", "1.0.0.0", "1.1.1.1", "10.0.0.1"}
DOC_PREFIXES = ("127.", "192.0.2.", "198.51.100.", "203.0.113.")  # loopback and RFC 5737 documentation ranges
PATTERNS = {
    "home path": re.compile(r"/(Users|home)/[A-Za-z][\w.-]*/"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "token": re.compile(
        r"\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{20,})"
    ),
    "work note": re.compile(r"(STATE\.md|CLAUDE\.md|AGENTS\.md|Co-Authored-By|Claude-Session)"),
}


def test_the_scan_sees_the_repository(tmp_path, monkeypatch):
    """Confirm the scan covers the repository's own files and reports each kind of finding when it is planted."""
    names = {p.name for p in FILES}
    assert {"README.md", "server.py", "SECURITY.md"} <= names
    planted = {
        "home path": "/ho" + "me/someone/notes",
        "private key": "-----BEGIN " + "PRIVATE KEY-----",
        "token": "gh" + "p_" + "a" * 24,
        "work note": "STATE" + ".md",
        "e-mail": "someone" + "@" + "mail.test",
        "IP address": "8.8." + "4.4",
    }
    monkeypatch.setitem(globals(), "ROOT", tmp_path)
    for kind, text in planted.items():
        (tmp_path / "x.md").write_text(text, encoding="utf-8")
        found = _findings(tmp_path / "x.md")
        assert len(found) == 1 and found[0].startswith(kind), (kind, found)


def _findings(path: Path) -> list[str]:
    """Return the privacy findings of one text file, as ``label in path`` strings."""
    rel = path.relative_to(ROOT)
    text = path.read_text(encoding="utf-8", errors="ignore")
    found = [
        f"{label} in {rel}"
        for label, rx in PATTERNS.items()
        if label not in FIXTURES.get(path.name, set()) and rx.search(text)
    ]
    if path.name in THIRD_PARTY:
        return found
    for m in EMAIL.finditer(text):
        domain = m.group(0).split("@")[1].lower()
        if not (domain in OK_EMAIL_DOMAINS or domain.endswith(".example")):
            found.append(f"e-mail {m.group(0)} in {rel}")
    for m in IPV4.finditer(text):
        parts = [int(x) for x in m.groups()]
        if not (m.group(0) in OK_IPS or any(x > 255 for x in parts) or m.group(0).startswith(DOC_PREFIXES)):
            found.append(f"IP address {m.group(0)} in {rel}")
    return found


def test_no_personal_data():
    """Find no personal path, address, IP, key material or work note in any tracked text file.

    One case for the whole tree on purpose: a new file must not change the number of tests the README states.
    """
    findings = [f for path in FILES for f in _findings(path)]
    assert not findings, "\n".join(findings)


def test_git_author_and_committer_are_one_consistent_public_address():
    """Every commit has the same author and committer address, and it is not a machine-local one."""
    out = _git("log", "--format=%ae%n%ce")
    if not out or not out.strip():
        pytest.skip("no git history here (unpacked archive or no commits yet)")
    # GitHub commits the merges it makes itself (the pull-request test merge and the squash merge) as
    # noreply@github.com; that address is GitHub's, not a contributor's, so it is left out of the check.
    addresses = {line.strip().lower() for line in out.splitlines() if line.strip()} - {GITHUB_COMMITTER}
    assert len(addresses) == 1, f"author/committer addresses differ: {len(addresses)} distinct"
    (address,) = addresses
    domain = address.rpartition("@")[2]
    assert "@" in address and "." in domain and not domain.endswith((".local", ".lan", ".internal", ".home")), (
        "the commit address looks machine-local"
    )
    expected = os.environ.get("PROFILE_MCP_EXPECTED_AUTHOR")
    if expected:
        assert address == expected.strip().lower()
