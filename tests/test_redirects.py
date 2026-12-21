# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Return-address validation and storage of blocked attempts and allowed addresses."""

import time

import pytest
from key_value.aio.stores.memory import MemoryStore

from profile_mcp.redirects import (
    ATTEMPT_TTL,
    MAX_ALLOWED,
    MAX_ATTEMPTS,
    RedirectStore,
    attempt_id,
    clean_name,
    validate_redirect,
)


@pytest.mark.parametrize(
    "uri",
    [
        "https://grok.com/oauth/cb",
        "https://app.example.com/a/b?x=1",
        "HTTPS://App.Example.COM/Cb",
        "http://localhost/callback",
        "http://127.0.0.1:8080/callback",
        "https://a.example:8443/cb",
    ],
)
def test_valid_addresses(uri):
    """Accept each well-formed address and lowercase its domain."""
    ok = validate_redirect(uri)
    assert ok.startswith(("https://", "http://"))
    assert ok.split("/")[2] == ok.split("/")[2].lower()  # domain normalized to lowercase


def test_normalizes_scheme_and_domain_but_not_the_path():
    """Lowercase scheme and domain but keep the path as written."""
    assert validate_redirect("HTTPS://App.Example.COM/Cb") == "https://app.example.com/Cb"


@pytest.mark.parametrize(
    "uri",
    [
        "",
        "   ",
        "http://evil.example/cb",
        "http://localhost.evil.example/cb",
        "ftp://a.example/cb",
        "javascript:alert(1)",
        "https://*.example.com/cb",
        "https://a.example/*",
        "https://a.example/cb#frag",
        "https://user:pw@a.example/cb",
        "https://a.example@evil.example/cb",
        "https://a.example\\@evil.example/",
        "https:///cb",
        "https://",
        "https://a b.example/cb",
        "https://a.example/../cb",
        "https://a.example/x/./cb",
        "https://café.example/cb",
        "https://-a.example/cb",
        "https://a..example/cb",
        "https://a.example:99999/cb",
        "https://a.example/<script>",
        "https://app.ex/cb[0-9]",
        "https://app.ex/cb]",
        "https://app.ex/cb;x",
        "http://localhost",
        "http://localhost/",
        "https://localhost/cb",
        "https://127.0.0.2/cb",
        "https://x.localhost/cb",
        "https://127.0.0.1/cb",
        "https://2130706433/cb",
        "https://10.0.0.1/cb",
        "http://127.0.0.2/cb",
        "https://a.example/" + "x" * 300,
        "app.example/cb",
        "custom-scheme://x/cb",
    ],
)
def test_refused_addresses(uri):
    """Refuse each malformed, unsafe or non-allowed address."""
    with pytest.raises(ValueError):
        validate_redirect(uri)


def test_non_text_refused():
    """Refuse a value that is not text."""
    with pytest.raises(ValueError):
        validate_redirect(None)  # type: ignore[arg-type]


@pytest.fixture
def rs():
    """Build a redirect store on an in-memory backend."""
    return RedirectStore(MemoryStore())


async def test_attempt_recorded_deduplicated_and_with_host(rs):
    """Record an attempt with its host and skip a repeat inside the dedup window."""
    assert await rs.record_attempt("https://grok.com/cb", "cid-1", "Grok")
    assert not await rs.record_attempt("https://grok.com/cb", "cid-1", "Grok")  # repeated in <60s: not rewritten
    t = (await rs.attempts())[0]
    assert (t.uri, t.host, t.client_id, t.name, t.times) == ("https://grok.com/cb", "grok.com", "cid-1", "Grok", 1)
    assert t.id == attempt_id("https://grok.com/cb")


async def test_attempt_with_invalid_address_is_not_stored(rs):
    """Store no attempt for an invalid address."""
    for u in ("http://evil.example/cb", "https://*.x.example/cb", "javascript:1"):
        assert not await rs.record_attempt(u, "c", "n")
    assert await rs.attempts() == []


async def test_attempt_expires_after_7_days(rs):
    """Drop attempts older than their seven-day lifetime."""
    await rs.record_attempt("https://old.example/cb", "c", "Old")
    e = await rs._state.get(key="state")
    e.attempts[attempt_id("https://old.example/cb")].when = time.time() - ATTEMPT_TTL - 5
    await rs._state.put(key="state", value=e)
    assert await rs.attempts() == []


async def test_full_list_refuses_the_new_one_and_keeps_the_old(rs):
    """Refuse a new attempt once the list is full, keeping the old ones until dismissed."""
    for i in range(MAX_ATTEMPTS):
        assert await rs.record_attempt(f"https://a{i}.example/cb", "c", f"n{i}")
    assert not await rs.record_attempt("https://legit.example/cb", "c", "Legit")  # full: refused
    hosts = {t.host for t in await rs.attempts()}
    assert len(hosts) == MAX_ATTEMPTS and "a0.example" in hosts and "legit.example" not in hosts
    assert await rs.dismiss_all() == MAX_ATTEMPTS
    assert await rs.record_attempt("https://legit.example/cb", "c", "Legit")


async def test_flood_with_a_new_client_id_on_every_registration_counts_once_per_address(rs):
    """Count a flood of new client ids for one address as a single attempt."""
    assert await rs.record_attempt("https://decoy.example/cb", "uuid-1", "Grok")
    for i in range(2, 30):  # real DCR: the client_id changes on every /register
        assert not await rs.record_attempt("https://decoy.example/cb", f"uuid-{i}", "Grok")
    t = (await rs.attempts())[0]
    assert len(await rs.attempts()) == 1 and t.times == 1 and t.client_id == "uuid-1"


async def test_name_loses_control_and_bidi_reversal_characters(rs):
    """Strip control and bidirectional-override characters from a client name."""
    await rs.record_attempt("https://x.example/cb", "c", "Claude\u202e\u0007 Official\u200b")
    assert (await rs.attempts())[0].name == "Claude Official"
    assert clean_name("a\u202eb") == "ab"


async def test_client_fields_are_truncated(rs):
    """Truncate an over-long client id and name."""
    await rs.record_attempt("https://x.example/cb", "c" * 900, "n" * 900)
    t = (await rs.attempts())[0]
    assert len(t.client_id) == 200 and len(t.name) == 80


async def test_allow_removes_the_attempt_and_the_list_applies(rs):
    """Move an address from the attempts to the allowed list and stop recording it as an attempt."""
    await rs.record_attempt("https://grok.com/cb", "c", "Grok")
    lib = await rs.allow("https://grok.com/cb")
    assert lib.host == "grok.com" and await rs.attempts() == []
    assert [x.uri for x in await rs.allowed()] == ["https://grok.com/cb"]
    assert not await rs.record_attempt("https://grok.com/cb", "c", "Grok")  # already allowed: not an attempt
    assert await rs.remove("https://grok.com/cb") and await rs.allowed() == []


async def test_allow_invalid_and_cap(rs):
    """Refuse to allow an invalid address or one past the cap; accept re-allowing an existing one."""
    with pytest.raises(ValueError):
        await rs.allow("http://evil.example/cb")
    for i in range(MAX_ALLOWED):
        await rs.allow(f"https://l{i}.example/cb")
    with pytest.raises(ValueError):
        await rs.allow("https://extra.example/cb")
    await rs.allow("https://l0.example/cb")  # re-allowing one that already exists is still ok


async def test_dismiss(rs):
    """Dismiss an attempt by id and report an unknown id as not found."""
    await rs.record_attempt("https://d.example/cb", "c", "D")
    assert await rs.dismiss(attempt_id("https://d.example/cb")) and await rs.attempts() == []
    assert not await rs.dismiss("missing")
