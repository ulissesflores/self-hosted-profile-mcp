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
        """Note the token this server sends on, and return the owner's account for any."""
        prov.sent_upstream.append(token)
        return AccessToken(token=token, client_id="app1", scopes=["read:user"], claims={"sub": "42"})

    prov.sent_upstream = []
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


def _sign(signed, key):
    """Return ``signed`` (header and claims) with its HMAC under ``key``, as a complete token."""
    return f"{signed}.{_b64(hmac.new(key, signed.encode(), 'sha256').digest())}"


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
    return _sign(f"{head}.{_b64(json.dumps(claims).encode())}", issuer._signing_key)


async def statuses(app, tokens):
    """Return the HTTP status of the same ``initialize`` request sent with each token."""
    headers = {"Accept": "application/json, text/event-stream"}
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://example.com") as c:
            return [
                (await c.post("/mcp", json=INITIALIZE, headers={**headers, "Authorization": f"Bearer {t}"})).status_code
                for t in tokens
            ]


async def test_a_token_this_server_did_not_issue_is_refused(stack):
    """Refuse a good token re-signed with another key, and a bare GitHub-style token; send none of them upstream.

    The first carries the same claims as the accepted one, so the signature is the only thing wrong with it.
    """
    prov, app = stack
    good = mint(prov, OWN)
    signed = good.rpartition(".")[0]
    assert _sign(signed, prov.jwt_issuer._signing_key) == good  # the same signing routine, with the right key
    foreign = _sign(signed, b"another-key-" + b"z" * 32)
    assert await statuses(app, [good, foreign, "gho_" + "a" * 36]) == [200, 401, 401]
    assert set(prov.sent_upstream) == {"upstream"}  # the stored upstream token, never the one the client sent


async def test_a_well_signed_token_for_another_audience_is_refused(stack):
    """Accept the token issued for this server; refuse it, and send it nowhere, with another audience or none."""
    prov, app = stack
    assert prov.jwt_issuer.audience == OWN
    assert await statuses(app, [mint(prov, a) for a in (OWN, *FOREIGN)]) == [200, 401, 401, 401, 401]
    assert set(prov.sent_upstream) == {"upstream"}  # a refused token is not sent on either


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
