# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Real HTTP path (ASGI) with a Bearer token: no token is 401; another account sees nothing; the owner reads."""

import httpx2 as httpx
import pytest
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.exceptions import ToolError
from fastmcp.server.auth.providers.jwt import StaticTokenVerifier

from profile_mcp.core import ProfileStore
from profile_mcp.server import build_server

TOKENS = {
    "tok-owner": {
        "client_id": "x",
        "scopes": [],
        "sub": "42",
        "sections": ["01-about-me", "02-accounts", "03-education"],
        "app": "Test",
        "app_key": "k1",
    },
    "tok-other": {"client_id": "y", "scopes": [], "sub": "999"},
    "tok-lookalike": {"client_id": "z", "scopes": [], "sub": "420"},  # the owner id is "42": exact match, not prefix
}


@pytest.fixture
def app(dirs):
    """Build the server with a static token verifier; return it with its ASGI app."""
    profile, proposals = dirs
    srv = build_server(ProfileStore(profile, proposals), StaticTokenVerifier(TOKENS), "42")
    return srv, srv.http_app(path="/mcp")


def factory(app):
    """Return an httpx client factory that routes every request to the ASGI app."""

    def make(**kw):
        """Build an in-process httpx client and drop any transport the caller passes."""
        kw.pop("transport", None)
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), **kw)

    return make


def client(app, token):
    """Return an MCP client that sends the given Bearer token."""
    t = StreamableHttpTransport("http://t/mcp", auth=token, httpx_client_factory=factory(app))
    return Client(t)


async def test_every_tool_has_auth(dirs):
    """Every registered tool has an auth check set; listed with a check that always passes, so none is filtered out."""
    srv = build_server(ProfileStore(*dirs), None, "42", _insecure_test_mode=True, _check_override=lambda ctx: True)
    tools = await srv.list_tools()
    assert len(tools) == 4
    for t in tools:
        assert t.auth is not None, t.name


async def test_no_token_is_401(app):
    """Answer 401 to a request without a token."""
    _, a = app
    async with a.router.lifespan_context(a):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a), base_url="http://t") as c:
            r = await c.post(
                "/mcp",
                json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                headers={"Accept": "application/json, text/event-stream"},
            )
            assert r.status_code == 401


async def test_owner_reads_the_profile(app):
    """Let the owner list the tools and read a section."""
    _, a = app
    async with a.router.lifespan_context(a):
        async with client(a, "tok-owner") as c:
            assert {t.name for t in await c.list_tools()} >= {"read_profile", "propose_fact"}
            r = await c.call_tool("read_section", {"name": "01-about-me"})
            assert "Alex Example" in r.content[0].text


# The old second case (`tok-renomeado`: same login as the owner, different numeric id) is now an id-only case:
# the login is no longer checked, so a lookalike numeric id stands in for it.
@pytest.mark.parametrize("tok", ["tok-other", "tok-lookalike"])
async def test_other_account_sees_nothing_and_calls_nothing(app, tok):
    """Hide every tool from another account and refuse each call as not authorized."""
    _, a = app
    async with a.router.lifespan_context(a):
        async with client(a, tok) as c:
            assert await c.list_tools() == []
            for name, args in [
                ("read_profile", {}),
                ("list_sections", {}),
                ("read_section", {"name": "01-about-me"}),
                ("propose_fact", {"section": "01-about-me", "fact": "x", "source": "y"}),
            ]:
                with pytest.raises(ToolError, match="not authorized"):
                    await c.call_tool(name, args)


async def test_proposal_from_another_account_is_not_written(app, dirs):
    """Refuse a proposal from another account and write no Markdown file in the queue."""
    _, a = app
    _, proposals = dirs
    async with a.router.lifespan_context(a):
        async with client(a, "tok-other") as c:
            with pytest.raises(ToolError, match="not authorized"):
                await c.call_tool("propose_fact", {"section": "01-about-me", "fact": "x", "source": "y"})
    assert list(proposals.glob("*.md")) == []
