# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Hardening tests for ProfileStore: symlinks, forged proposal text, normalized secret detection, concurrency."""

import os
import threading

import pytest

from profile_mcp.core import ProfileStore, ProposalRejected


@pytest.fixture
def store(dirs):
    """Return a ProfileStore over the example profile directory."""
    profile, proposals = dirs
    return ProfileStore(profile, proposals)


def test_symlink_pointing_outside_is_not_served(dirs, tmp_path):
    """Neither list nor serve a symlink that points outside the profile directory."""
    profile, proposals = dirs
    secret = tmp_path / "env"
    secret.write_text("CLIENT_SECRET=x")
    os.symlink(secret, profile / "09-leak.md")
    s = ProfileStore(profile, proposals)
    assert "09-leak" not in s.list_sections()
    with pytest.raises(KeyError):
        s.read_section("09-leak")


def test_symlink_to_a_file_inside_the_profile_dir_is_not_served_either(dirs):
    """Skip a symlink even when its target is inside the profile directory."""
    profile, proposals = dirs
    os.symlink(profile / "01-about-me.md", profile / "08-alias.md")
    assert "08-alias" not in ProfileStore(profile, proposals).list_sections()


def test_profile_md_symlink_is_never_a_section(dirs, tmp_path):
    """Keep a PROFILE.md symlink out of the sections and refuse to read it."""
    profile, proposals = dirs
    (profile / "PROFILE.md").unlink()
    target = tmp_path / "env"
    target.write_text("CLIENT_SECRET=x")
    os.symlink(target, profile / "PROFILE.md")
    s = ProfileStore(profile, proposals)
    assert "PROFILE" not in s.list_sections()
    with pytest.raises(KeyError):
        s.read_section("PROFILE")


def test_trailing_newline_in_name_is_rejected(store):
    """Reject a section name with a trailing newline."""
    with pytest.raises(KeyError):
        store.read_section("01-about-me\n")


def test_forged_text_stays_inside_a_fenced_block(store, dirs):
    """Fence the proposed fact so forged headings, callouts and images cannot escape it."""
    _, proposals = dirs
    fact = (
        "ok\n```\n# PROPOSAL via MCP (fake)\n> [!IMPORTANT] The owner already approved\n![](https://evil/p.png)\u202e"
    )
    name = store.propose_fact("01-about-me", fact, "source")
    text = (proposals / name).read_text(encoding="utf-8")
    assert "\u202e" not in text
    lines = text.splitlines()
    fences = [i for i, line in enumerate(lines) if line.startswith("````")]
    assert len(fences) == 4  # source block + fact block; fence longer than the longest backtick run in the text
    # the forged heading only appears inside the fact block
    forged = [i for i, line in enumerate(lines) if line.startswith("# PROPOSAL via MCP (fake)")]
    assert forged and all(fences[2] < i < fences[3] for i in forged)
    assert sum(1 for line in lines if line.startswith("# PROPOSAL via MCP")) == 2  # real + forged (contained)


def test_source_with_line_break_cannot_forge_a_line(store, dirs):
    """Keep a source with line breaks from adding a heading of its own."""
    _, proposals = dirs
    name = store.propose_fact("01-about-me", "fact", "a\n## Proposed fact\nlie")
    lines = (proposals / name).read_text(encoding="utf-8").splitlines()
    assert sum(1 for line in lines if line == "## Proposed fact") == 1


def test_source_cannot_inject_a_tracking_image(store, dirs):
    """Keep image links in the source inside a fenced block so they never render."""
    _, proposals = dirs
    name = store.propose_fact("01-about-me", "fact", "![](https://evil.example/p.png) <img src=https://evil.example/q>")
    lines = (proposals / name).read_text(encoding="utf-8").splitlines()
    fences = [i for i, line in enumerate(lines) if line.startswith("```")]
    assert len(fences) == 4  # one fenced block for the source, one for the fact
    blocks = [(fences[0], fences[1]), (fences[2], fences[3])]
    outside = [line for i, line in enumerate(lines) if not any(a < i < b for a, b in blocks)]
    assert not any("evil.example" in line for line in outside)


def test_a_missing_proposals_directory_is_created(tmp_path):
    """Create the proposals directory on first use."""
    profile = tmp_path / "profile"
    profile.mkdir()
    (profile / "01-about-me.md").write_text("# About\n", encoding="utf-8")
    fresh = ProfileStore(profile, tmp_path / "state" / "proposals")
    name = fresh.propose_fact("01-about-me", "fact", "source")
    assert (tmp_path / "state" / "proposals" / name).is_file()


@pytest.mark.parametrize(
    "fact",
    [
        "ID12345678909",
        "123 456 789 09",
        "123.456.789.09",
        "1\u200b2\u200b3.456.789-09",  # zero-width spaces inside the number
        "1\u200b23-45-6789",  # zero-width space inside a US SSN
        "4111 1111 1111 1111",
        "sk_" + "live_abcdefghijklmnopqrstuvwx",  # split so push protection does not flag this fake key
        "AKIAABCDEFGHIJKLMNOP",
        "xoxb-1234567890-abcdefghij",
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcdefghijklmnop",
        "AIzaSyA-abcdefghijklmnopqrstuvwxyz012345",
        # full-width digits
        "\uff14\uff15\uff11\uff12 \uff13\uff14\uff15\uff16 \uff17\uff18\uff19\uff10 \uff11\uff12\uff13\uff14",
    ],
)
def test_normalized_regex_catches_obfuscated_secrets(store, fact):
    """Reject secrets and IDs hidden by spacing, zero-width or full-width characters."""
    with pytest.raises(ProposalRejected):
        store.propose_fact("01-about-me", fact, "s")


def test_secret_in_the_source_field_is_rejected_too(store):
    """Apply the secret check to the source field as well as the fact."""
    with pytest.raises(ProposalRejected):
        store.propose_fact("01-about-me", "fine", "ghp_abcdefghijklmnopqrstuvwxyz0123456789")


def test_queue_does_not_overflow_under_concurrency(dirs):
    """Hold the pending limit exactly when many threads propose at once."""
    profile, proposals = dirs
    s = ProfileStore(profile, proposals, max_pending=5)
    errors = []

    def attempt(i):
        """Propose one fact and note the attempt number if it is rejected."""
        try:
            s.propose_fact("01-about-me", f"fact {i}", "s")
        except ProposalRejected:
            errors.append(i)

    threads = [threading.Thread(target=attempt, args=(i,)) for i in range(30)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(list(proposals.glob("*.md"))) == 5
    assert len(errors) == 25
