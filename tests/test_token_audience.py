# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""A token issued for another server is refused, even when everything else about it is valid.

The MCP security page forbids a server from accepting a token that was not issued for it. Other tests refuse tokens
signed with another key, which a server could do without ever reading the audience. Here the refused token is signed
with this server's key, names this server as issuer, is not expired and is bound to a live grant of the owner: the
audience is the only thing wrong with it. The check itself is FastMCP's (ADR 0007), so the last test takes it away
and shows that the same request then gets in; without that, a refusal for some other reason would look the same.
"""

import base64
import copy
import hmac
import json
import time
from types import SimpleNamespace

import httpx2 as httpx
import pytest
from fastmcp.server.auth import AccessToken
from fastmcp.server.auth.jwt_issuer import JWTIssuer
from fastmcp.server.auth.oauth_proxy.models import JTIMapping, UpstreamTokenSet
from key_value.aio.stores.memory import MemoryStore

from profile_mcp.core import ProfileStore
from profile_mcp.grants import app_key
from profile_mcp.server import build_server, make_provider

ENV = {
    "PROFILE_GITHUB_CLIENT_ID": "id",
    "PROFILE_GITHUB_CLIENT_SECRET": "secret",
    "PROFILE_BASE_URL": "https://example.com",
    "PROFILE_JWT_SIGNING_KEY": "k" * 40,
    "PROFILE_OWNER_GITHUB_ID": "42",
}
CB = "https://app.example/cb"
OWN = "https://example.com/mcp"
ABSENT = "no aud claim"
FOREIGN = ("https://other.example/mcp", "https://example.com/other", None, ABSENT)
INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}},
}


@pytest.fixture
async def stack(dirs):
    """Build the real provider and server with one live grant whose upstream session belongs to the owner."""
    store = ProfileStore(*dirs)
    prov = make_provider(ENV, store.list_sections, storage=MemoryStore())
    app = build_server(store, prov, "42", grants=prov.grants).http_app(path="/mcp")

    async def verify(token):
        """Return the owner's account for any upstream token."""
        return AccessToken(token=token, client_id="app1", scopes=["read:user"], claims={"sub": "42"})

    prov._token_validator = SimpleNamespace(verify_token=verify)
    now = time.time()
    await prov._upstream_token_store.put(
        key="up1",
        value=UpstreamTokenSet(
            upstream_token_id="up1",
            access_token="upstream",
            refresh_token=None,
            refresh_token_expires_at=None,
            expires_at=now + 3600,
            token_type="Bearer",
            scope="read:user",
            client_id="app1",
            created_at=now,
        ),
    )
    await prov._jti_mapping_store.put(key="j1", value=JTIMapping(jti="j1", upstream_token_id="up1", created_at=now))
    await prov.grants.grant("app1", CB, "App One", ["01-about-me"])
    await prov.grants.bind("up1", app_key("app1", CB))
    return prov, app


def _b64(data):
    """Return base64url without padding, as in a JWT."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def mint(prov, audience):
    """Return a token from this server's own issuer that differs from a good one in the audience only.

    ``None`` writes an empty ``aud``; ``ABSENT`` leaves the claim out and signs again with the server's key.
    """
    issuer = copy.copy(prov.jwt_issuer)
    issuer.audience = audience
    token = issuer.issue_access_token(client_id="app1", scopes=["read:user"], jti="j1", expires_in=600)
    if audience != ABSENT:
        return token
    head, body, _ = token.split(".")
    claims = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    del claims["aud"]
    signed = f"{head}.{_b64(json.dumps(claims).encode())}"
    return f"{signed}.{_b64(hmac.new(issuer._signing_key, signed.encode(), 'sha256').digest())}"


async def statuses(app, tokens):
    """Return the HTTP status of the same ``initialize`` request sent with each token."""
    headers = {"Accept": "application/json, text/event-stream"}
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://example.com") as c:
            return [
                (await c.post("/mcp", json=INITIALIZE, headers={**headers, "Authorization": f"Bearer {t}"})).status_code
                for t in tokens
            ]


async def test_a_well_signed_token_for_another_audience_is_refused(stack):
    """Accept the token issued for this server; refuse the same token with another audience or with none."""
    prov, app = stack
    assert prov.jwt_issuer.audience == OWN
    assert await statuses(app, [mint(prov, a) for a in (OWN, *FOREIGN)]) == [200, 401, 401, 401, 401]


async def test_without_the_audience_check_the_same_tokens_get_in(stack, monkeypatch):
    """Take only the audience comparison away: the tokens refused above are accepted, so it was what refused them."""
    prov, app = stack
    verify = JWTIssuer.verify_token

    def blind(self, token, *args, **kwargs):
        """Run every check of the original with the expected audience set to whatever the token carries."""
        body = token.split(".")[1]
        loose = copy.copy(self)
        loose.audience = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))).get("aud")
        return verify(loose, token, *args, **kwargs)

    monkeypatch.setattr(JWTIssuer, "verify_token", blind)
    assert await statuses(app, [mint(prov, a) for a in FOREIGN]) == [200, 200, 200, 200]
