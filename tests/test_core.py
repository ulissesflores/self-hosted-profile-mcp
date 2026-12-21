# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Tests for ProfileStore: closed section list, no path escape, proposal queue."""

import pytest

from profile_mcp.core import ProfileStore, ProposalRejected


@pytest.fixture
def store(dirs):
    """Return a ProfileStore over the example profile directory."""
    profile, proposals = dirs
    return ProfileStore(profile, proposals)


def test_lists_only_numbered_sections(store):
    """List only the numbered section files, in order."""
    assert store.list_sections() == ["01-about-me", "02-accounts", "03-education"]


def test_profile_md_is_never_listed_as_a_section(store):
    """Keep PROFILE.md out of the section list."""
    assert "PROFILE" not in store.list_sections()
    assert all(not s.upper().startswith("PROFILE") for s in store.list_sections())


def test_reads_section(store):
    """Return the text of a listed section."""
    assert "Alex Example" in store.read_section("01-about-me")


@pytest.mark.parametrize(
    "name",
    [
        "../secrets.sops",
        "secrets.sops",
        "PASTE-INTO-CHAT",
        "01-about-me.md",
        "/etc/passwd",
        "",
        "01-about-me\x00",
        "PROFILE",
        "PROFILE.md",
    ],
)
def test_rejects_name_outside_the_list(store, name):
    """Raise KeyError for any name that is not a listed section."""
    with pytest.raises(KeyError):
        store.read_section(name)


def test_section_numbered_10_or_more_is_listed(dirs):
    """List and serve sections numbered 10 or higher."""
    profile, proposals = dirs
    (profile / "12-travel.md").write_text("# 12 - Travel\n\nWindow seat\n", encoding="utf-8")
    s = ProfileStore(profile, proposals)
    assert s.list_sections() == ["01-about-me", "02-accounts", "03-education", "12-travel"]
    assert "Window seat" in s.read_section("12-travel")


@pytest.mark.parametrize(
    "filename",
    [
        "1-short.md",
        "001-three-digits.md",
        "01-Upper.md",
        "01-under_score.md",
        "01-.md",
        "01-x.md.bak",
        "01-x.txt",
        "xx-letters.md",
        "01 space.md",
        ".01-hidden.md",
        "01-x.sops.yaml",
        "age-key.md",
    ],
)
def test_odd_file_names_are_never_listed_or_served(dirs, filename):
    """Ignore files whose names do not match the section pattern."""
    profile, proposals = dirs
    (profile / filename).write_text("odd", encoding="utf-8")
    s = ProfileStore(profile, proposals)
    assert s.list_sections() == ["01-about-me", "02-accounts", "03-education"]
    with pytest.raises(KeyError):
        s.read_section(filename.removesuffix(".md"))


def test_directory_named_like_a_section_is_not_listed(dirs):
    """Skip a directory that has a section-style name."""
    profile, proposals = dirs
    (profile / "09-folder.md").mkdir()
    assert "09-folder" not in ProfileStore(profile, proposals).list_sections()


def test_never_serves_the_encrypted_file(store):
    """Keep the encrypted file and unrelated files out of every section's text."""
    for s in store.list_sections():
        assert "encrypted" not in store.read_section(s)
        assert "outside" not in store.read_section(s)


def test_proposal_writes_a_file_in_the_proposals_folder(store, dirs):
    """Write one proposal file with the section, fact and source."""
    _, proposals = dirs
    name = store.propose_fact("01-about-me", "Prefers coffee without sugar", "chat with an assistant")
    files = list(proposals.glob("*.md"))
    assert [f.name for f in files] == [name]
    text = files[0].read_text(encoding="utf-8")
    assert "01-about-me" in text and "coffee without sugar" in text and "assistant" in text
    assert "PROPOSAL" in text


def test_proposal_does_not_change_the_profile(store, dirs):
    """Leave every profile file byte-for-byte unchanged when a fact is proposed."""
    profile, _ = dirs
    before = {p.name: p.read_bytes() for p in profile.iterdir()}
    store.propose_fact("01-about-me", "fact", "source")
    assert {p.name: p.read_bytes() for p in profile.iterdir()} == before


@pytest.mark.parametrize(
    "fact",
    [
        "my national id is 123.456.789-09",
        "my SSN is 123-45-6789",
        "123-45-6789",
        "key sk-ant-api03-abcdefghijklmnopqrstuvwx",
        "token ghp_abcdefghijklmnopqrstuvwxyz0123456789",
        "AGE-SECRET-KEY-1QQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQ",
        "-----BEGIN OPENSSH PRIVATE KEY-----",
        "",
        "   ",
        "x" * 2001,
    ],
)
def test_proposal_rejects_sensitive_empty_or_large(store, fact):
    """Reject facts that look like secrets or IDs, are blank, or are too long."""
    with pytest.raises(ProposalRejected):
        store.propose_fact("01-about-me", fact, "source")


def test_proposal_rejects_unknown_section(store):
    """Reject a proposal for a section that does not exist."""
    with pytest.raises(ProposalRejected):
        store.propose_fact("../x", "fact", "source")


def test_proposal_rejects_section_that_is_not_listed(store):
    """Reject a proposal for PROFILE, which is not a section."""
    with pytest.raises(ProposalRejected):
        store.propose_fact("PROFILE", "fact", "source")


def test_proposal_limits_the_queue(dirs):
    """Reject new proposals once max_pending are waiting."""
    profile, proposals = dirs
    s = ProfileStore(profile, proposals, max_pending=3)
    for i in range(3):
        s.propose_fact("01-about-me", f"fact {i}", "s")
    with pytest.raises(ProposalRejected):
        s.propose_fact("01-about-me", "fact 4", "s")


def test_proposal_names_are_unique_within_the_same_second(store):
    """Give proposals made in the same second distinct file names."""
    names = {store.propose_fact("01-about-me", f"fact {i}", "s") for i in range(5)}
    assert len(names) == 5
