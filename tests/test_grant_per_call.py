# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""One token, one tool, one sequence: answered, narrowed, revoked.

Other tests check that the grant is read again when a token is loaded, and that the tools filter by the sections a
token carries. Here both run together, through the real provider and the HTTP application: the token stays
the same while its grant is narrowed and then revoked. The last test keeps the first answer of the token check instead of reading the grant again, and
the same sequence then goes on being answered; without that, a refusal for some other reason would look the same.
"""

import httpx2 as httpx
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.exceptions import ToolError
from mcp.shared.exceptions import MCPError
from test_token_audience import CB, OWN, mint
from test_token_audience import stack as stack  # the fixture: a real provider with one live grant

from profile_mcp.grants import app_key

SECTION = "01-about-me"
OTHER = "02-accounts"


async def read(app, token, section):
    """Call ``read_section`` over HTTP and return ``answered``, ``denied`` (by the tool) or the HTTP status."""
    statuses = []

    async def note(response):
        """Keep each HTTP status: the MCP client reports a refused token only as a generic error."""
        statuses.append(response.status_code)

    def factory(**kw):
        """Build an httpx client wired to the ASGI app, dropping the transport the caller passes."""
        kw.pop("transport", None)
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), **{**kw, "event_hooks": {"response": [note]}})

    try:
        transport = StreamableHttpTransport("https://example.com/mcp", auth=token, httpx_client_factory=factory)
        async with Client(transport) as c:
            await c.call_tool("read_section", {"name": section})
            return "answered"
    except ToolError:
        return "denied"
    except (MCPError, httpx.HTTPStatusError):
        return statuses[-1]


async def sequence(prov, app):
    """Read two sections with one token under a grant of both, after one is taken away, and after the revocation."""
    token, key = mint(prov, OWN), app_key("app1", CB)
    await prov.grants.update_sections(key, [SECTION, OTHER])
    async with app.router.lifespan_context(app):
        seen = [await read(app, token, SECTION), await read(app, token, OTHER)]
        await prov.grants.update_sections(key, [OTHER])
        seen += [await read(app, token, SECTION), await read(app, token, OTHER)]
        await prov.revoke_app(key)
        return [*seen, await read(app, token, SECTION), await read(app, token, OTHER)]


async def test_the_same_call_follows_the_grant_until_it_is_revoked(stack):
    """Answer a call, refuse the same call once its section is taken away, and refuse the token once revoked."""
    assert await sequence(*stack) == ["answered", "answered", "denied", "answered", 401, 401]


async def test_without_reading_the_grant_again_the_revoked_call_is_answered(stack, monkeypatch):
    """Keep the first answer of the token check: the narrowed and the revoked grant change nothing any more."""
    prov, app = stack
    real, kept = type(prov).load_access_token, {}

    async def once(self, token):
        """Check the token the first time only."""
        if token not in kept:
            kept[token] = await real(self, token)
        return kept[token]

    monkeypatch.setattr(type(prov), "load_access_token", once)
    assert await sequence(prov, app) == ["answered"] * 6
