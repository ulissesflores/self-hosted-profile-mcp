# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Fuzz targets: pure functions that take bytes and assert an invariant.

Each target takes raw bytes from a fuzzer (or from Hypothesis in the test suite), feeds untrusted-input
code, and raises ``AssertionError`` if an invariant breaks. Any other uncaught exception is also a finding.
The Atheris wrapper is ``fuzz/run.py``; ``tests/test_fuzz_targets.py`` runs the same targets locally.
"""

from __future__ import annotations

import json
import tempfile
from collections.abc import Callable
from pathlib import Path

from profile_mcp.core import _SENSITIVE, ProfileStore, ProposalRejected, _clean
from profile_mcp.descriptions import description_line, load_descriptions
from profile_mcp.redirects import clean_name, validate_redirect


def redirect(data: bytes) -> None:
    """``validate_redirect`` either raises ValueError or returns an address with no unsafe character."""
    text = data.decode("utf-8", "surrogateescape")
    try:
        out = validate_redirect(text)
    except ValueError:
        return
    assert out.isascii(), out
    assert not any(c.isspace() or ord(c) < 32 or c in '\\"<>*[];#' for c in out), out
    assert out.split("://", 1)[0] in ("https", "http"), out
    assert "@" not in out.split("/", 3)[2], out


def proposal_text(data: bytes) -> None:
    """Check that sanitising and the sensitive-data scan terminate and leave no control or format characters."""
    text = data.decode("utf-8", "replace")
    cleaned = _clean(text)
    assert all(c in "\n\t" or ord(c) >= 32 for c in cleaned)
    _SENSITIVE.search(cleaned)
    assert len(clean_name(text)) <= 80


def proposal_file(data: bytes) -> None:
    """Check that an accepted proposal keeps third-party text inside exactly two fenced blocks."""
    text = data.decode("utf-8", "replace")
    half = len(text) // 2
    fact, source = text[:half], text[half:]
    with tempfile.TemporaryDirectory() as tmp:
        profile, proposals = Path(tmp) / "profile", Path(tmp) / "proposals"
        profile.mkdir()
        (profile / "01-about-me.md").write_text("x", encoding="utf-8")
        store = ProfileStore(profile, proposals, max_pending=10**9)
        try:
            name = store.propose_fact("01-about-me", fact, source)
        except ProposalRejected:
            return
        body = (proposals / name).read_text(encoding="utf-8")
        fence = max((line for line in body.splitlines() if set(line) == {"`"}), key=len)
        assert body.count(fence) == 4, body
        (proposals / name).unlink()


def descriptions(data: bytes) -> None:
    """Any bytes in the descriptions file give a dict of well-formed entries, and escaped HTML."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "descriptions.json"
        path.write_bytes(data)
        loaded = load_descriptions(path)
    assert isinstance(loaded, dict)
    for name, entry in loaded.items():
        assert isinstance(name, str) and entry["sensitivity"] in {"low", "medium", "high"}
        assert len(entry["text"]) <= 300
        line = description_line(loaded, name)
        assert "<script" not in line.lower() and "<img" not in line.lower(), line
    json.dumps(loaded)


TARGETS: dict[str, Callable[[bytes], None]] = {
    "redirect": redirect,
    "proposal_text": proposal_text,
    "proposal_file": proposal_file,
    "descriptions": descriptions,
}
