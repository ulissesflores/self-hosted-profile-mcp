# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Every call is filtered by the app's grant (the `sections` claim); secret files are never exposed."""

import httpx2 as httpx
import pytest
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.exceptions import ToolError
from fastmcp.server.auth.providers.jwt import StaticTokenVerifier
from key_value.aio.stores.memory import MemoryStore

from profile_mcp.core import ProfileStore
from profile_mcp.grants import GrantStore
from profile_mcp.server import build_server

OWNER = {"sub": "42", "scopes": []}
TOKENS = {
    "tok-a": {**OWNER, "client_id": "a", "sections": ["01-about-me", "03-education"], "app": "App A", "app_key": "ka"},
    "tok-b": {
        **OWNER,
        "client_id": "b",
        "sections": ["01-about-me", "02-accounts", "03-education"],
        "app": "App B",
        "app_key": "kb",
    },
    "tok-empty": {**OWNER, "client_id": "c", "sections": [], "app": "App C", "app_key": "kc"},
    "tok-no-claim": {**OWNER, "client_id": "d"},
    "tok-secrets": {
        **OWNER,
        "client_id": "e",
        "sections": ["secrets", "../secrets.sops", "PROFILE"],
        "app": "E",
        "app_key": "ke",
    },
}


@pytest.fixture
def ctx(dirs):
    """Return a grant store and the ASGI app of a server that uses it."""
    profile, proposals = dirs
    grants = GrantStore(MemoryStore())
    srv = build_server(ProfileStore(profile, proposals), StaticTokenVerifier(TOKENS), "42", grants=grants)
    return grants, srv.http_app(path="/mcp")


def cli(app, token):
    """Return an MCP client that reaches the in-memory ASGI app with the given bearer token."""

    def f(**kw):
        """Build an httpx client wired to the ASGI app, dropping the transport the caller passes."""
        kw.pop("transport", None)
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), **kw)

    return Client(StreamableHttpTransport("http://t/mcp", auth=token, httpx_client_factory=f))


async def test_app_a_sees_only_two_sections(ctx):
    """Show an app only the sections granted to it, in the list, in reads and in the profile."""
    _, a = ctx
    async with a.router.lifespan_context(a):
        async with cli(a, "tok-a") as c:
            assert (await c.call_tool("list_sections", {})).data == ["01-about-me", "03-education"]
            assert "Alex Example" in (await c.call_tool("read_section", {"name": "01-about-me"})).content[0].text
            profile = (await c.call_tool("read_profile", {})).content[0].text
            assert "Alex Example" in profile and "Secret03" in profile and "02 - Accounts" not in profile


async def test_not_granted_is_indistinguishable_from_nonexistent(ctx):
    """Return the same error for a section that is not granted and one that does not exist."""
    _, a = ctx
    async with a.router.lifespan_context(a):
        async with cli(a, "tok-a") as c:
            msgs = []
            for name in ("02-accounts", "99-does-not-exist"):
                with pytest.raises(ToolError) as e:
                    await c.call_tool("read_section", {"name": name})
                msgs.append(str(e.value))
            assert msgs[0] == msgs[1]


async def test_app_b_sees_everything(ctx):
    """Show every section to an app that was granted all of them."""
    _, a = ctx
    async with a.router.lifespan_context(a):
        async with cli(a, "tok-b") as c:
            assert len((await c.call_tool("list_sections", {})).data) == 3
            assert "02 - Accounts" in (await c.call_tool("read_profile", {})).content[0].text


@pytest.mark.parametrize("tok", ["tok-empty", "tok-no-claim"])
async def test_without_a_grant_sees_nothing(ctx, tok):
    """List no section, and answer reads with the masked error, for a token whose sections are empty or missing."""
    _, a = ctx
    async with a.router.lifespan_context(a):
        async with cli(a, tok) as c:
            assert (await c.call_tool("list_sections", {})).data == []
            with pytest.raises(ToolError, match="unknown section; use list_sections"):
                await c.call_tool("read_profile", {})
            with pytest.raises(ToolError, match="unknown section; use list_sections"):
                await c.call_tool("read_section", {"name": "01-about-me"})


async def test_secrets_and_files_outside_the_list_are_never_served(ctx):
    """Refuse names outside the closed list even when a token claims them."""
    _, a = ctx
    async with a.router.lifespan_context(a):
        async with cli(a, "tok-secrets") as c:  # forged/malicious claim with names outside the closed list
            assert (await c.call_tool("list_sections", {})).data == []
            for name in ("secrets", "secrets.sops.yaml", "../secrets.sops", "PROFILE", "PASTE-INTO-CHAT"):
                with pytest.raises(ToolError, match="unknown section; use list_sections"):
                    await c.call_tool("read_section", {"name": name})
            with pytest.raises(ToolError, match="unknown section; use list_sections"):
                await c.call_tool("read_profile", {})


async def test_access_is_recorded_without_content(ctx):
    """Log which app read which section without storing the content."""
    grants, a = ctx
    async with a.router.lifespan_context(a):
        async with cli(a, "tok-a") as c:
            await c.call_tool("read_section", {"name": "01-about-me"})
            await c.call_tool("read_profile", {})
    items = await grants.accesses()
    assert {(x.app, x.section) for x in items} == {("App A", "01-about-me"), ("App A", "03-education")}
    assert all("Alex Example" not in x.model_dump_json() for x in items)


async def test_propose_fact_respects_the_grant(dirs):
    """Allow proposals only on granted sections and mask the error for the rest."""
    profile, proposals = dirs
    srv = build_server(ProfileStore(profile, proposals), StaticTokenVerifier(TOKENS), "42")
    a = srv.http_app(path="/mcp")
    async with a.router.lifespan_context(a):
        async with cli(a, "tok-a") as c:
            ok = await c.call_tool("propose_fact", {"section": "01-about-me", "fact": "new", "source": "t"})
            assert "recorded" in ok.content[0].text
            msgs = []
            for sec in ("02-accounts", "99-does-not-exist"):
                with pytest.raises(ToolError) as e:
                    await c.call_tool("propose_fact", {"section": sec, "fact": "x", "source": "t"})
                msgs.append(str(e.value))
            assert msgs[0] == msgs[1]
