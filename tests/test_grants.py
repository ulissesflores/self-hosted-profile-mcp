# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Tests for GrantStore: per-app grants, bindings, access log and time formatting."""

import pytest
from key_value.aio.stores.memory import MemoryStore

from profile_mcp.grants import GrantStore, app_key, format_utc, host_of


@pytest.fixture
def g():
    """Return a grant store backed by memory."""
    return GrantStore(MemoryStore())


async def test_key_depends_on_client_and_host_not_on_the_path(g):
    """The app key varies with the client id and the host, not the path; two clients on one host hold separate grants."""
    a = app_key("c", "https://x.example/a")
    assert a == app_key("c", "https://X.example/b?q=1")
    assert a != app_key("c", "https://y.example/a") and a != app_key("d", "https://x.example/a")
    assert host_of("https://x.example:8443/p") == "x.example"
    one = await g.grant("c", "https://x.example/a", "One", ["01"])
    two = await g.grant("d", "https://x.example/a", "Two", ["02"])
    assert (await g.get(one.key)).sections == ["01"] and (await g.get(two.key)).sections == ["02"]


async def test_grant_update_remove(g):
    """Create, update, bind and remove a grant, with sections sorted and de-duplicated."""
    gr = await g.grant("c", "https://x.example/a", "My app", ["02", "01", "01"])
    assert gr.sections == ["01", "02"] and (await g.get(gr.key)).name == "My app"
    assert (await g.update_sections(gr.key, ["01"])).sections == ["01"]
    assert await g.update_sections("nothing", ["01"]) is None
    await g.bind("up", gr.key)
    assert await g.key_for_upstream("up") == gr.key
    assert await g.remove(gr.key) == ["up"]
    assert await g.get(gr.key) is None and await g.key_for_upstream("up") is None
    assert await g.remove(gr.key) == []


async def test_bind_without_a_grant_fails(g):
    """Raise KeyError when binding an upstream token to a missing grant."""
    with pytest.raises(KeyError):
        await g.bind("up", "missing")


async def test_accesses_are_capped_and_last_access_is_set(g):
    """Keep at most 1000 access records and stamp the grant's last access."""
    gr = await g.grant("c", "https://x.example/a", "App", ["01"])
    for _ in range(1100):
        await g.record_access(gr.key, "App", "01")
    assert len(await g.accesses(limit=5000)) == 1000
    assert (await g.get(gr.key)).last_access is not None


def test_format_utc():
    """Format a timestamp as UTC text, and None as the word never."""
    assert format_utc(0) == "1970-01-01 00:00:00 UTC" and format_utc(None) == "never"
