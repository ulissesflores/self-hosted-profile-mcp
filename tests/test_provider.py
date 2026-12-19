# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""OwnerGitHubProvider: single-account login, per-app grants bound to tokens, pending-consent hand-off."""
import time
from types import SimpleNamespace

import pytest
from fastmcp.server.auth import AccessToken
from fastmcp.server.auth.oauth_proxy.models import JTIMapping
from key_value.aio.stores.memory import MemoryStore
from mcp.server.auth.provider import TokenError

from profile_mcp.server import OwnerGitHubProvider, make_provider

ENV = {
    "PROFILE_GITHUB_CLIENT_ID": "id",
    "PROFILE_GITHUB_CLIENT_SECRET": "secret",
    "PROFILE_BASE_URL": "https://example.com",
    "PROFILE_JWT_SIGNING_KEY": "k" * 40,
    "PROFILE_OWNER_GITHUB_ID": "42",
}


CB = "https://app.example/cb"


class FakeCodes:
    def __init__(self):
        self.deleted = []

    async def get(self, key):
        return SimpleNamespace(idp_tokens={"access_token": "tok-" + key}, client_id="app1", redirect_uri=CB, code_challenge=None)

    async def delete(self, key):
        self.deleted.append(key)
        return True


class FakeVerifier:
    def __init__(self, sub):
        self.sub = sub

    async def verify_token(self, token):
        return None if self.sub is None else SimpleNamespace(claims={"sub": self.sub})


@pytest.fixture
def prov():
    p = make_provider(ENV, lambda: ["01-about-me", "02-accounts", "03-education"], storage=MemoryStore())
    p.set_mcp_path("/mcp")
    return p


def test_make_provider_is_a_subclass_with_minimal_scope_and_ttl(prov):
    assert isinstance(prov, OwnerGitHubProvider)
    assert prov.required_scopes == ["read:user"]
    assert prov._client_registration_ttl_seconds == 30 * 86400


def test_short_jwt_key_refused():
    with pytest.raises(ValueError):
        make_provider({**ENV, "PROFILE_JWT_SIGNING_KEY": "short"})


def test_jwt_key_equal_to_the_secret_refused():
    with pytest.raises(ValueError):
        make_provider({**ENV, "PROFILE_JWT_SIGNING_KEY": "s" * 40, "PROFILE_GITHUB_CLIENT_SECRET": "s" * 40})


async def test_code_exchange_denies_another_account_before_issuing(prov):
    prov._code_store = FakeCodes()
    prov._token_validator = FakeVerifier("999")
    ac = SimpleNamespace(code="abc")
    with pytest.raises(TokenError) as e:
        await prov.exchange_authorization_code(SimpleNamespace(), ac)
    assert e.value.error == "invalid_grant"
    assert prov._code_store.deleted == ["abc"]  # code burned, nothing issued


async def test_code_exchange_denies_invalid_token(prov):
    prov._code_store = FakeCodes()
    prov._token_validator = FakeVerifier(None)
    with pytest.raises(TokenError):
        await prov.exchange_authorization_code(SimpleNamespace(), SimpleNamespace(code="abc"))


async def test_right_account_without_a_grant_gets_no_token(prov):
    prov._code_store = FakeCodes()
    prov._token_validator = FakeVerifier("42")
    with pytest.raises(TokenError) as e:
        await prov.exchange_authorization_code(SimpleNamespace(), SimpleNamespace(code="abc"))
    assert e.value.error == "invalid_grant"
    assert prov._code_store.deleted == ["abc"]


def install_parent(monkeypatch, prov, upstream="up1", jti="j1"):
    """The parent issues a real JWT and the jti->upstream mapping; load returns the right account."""
    parent = OwnerGitHubProvider.__mro__[1]

    async def exchange(self, client, ac):
        tok = self.jwt_issuer.issue_access_token(client_id="app1", scopes=["read:user"], jti=jti, expires_in=3600)
        await self._jti_mapping_store.put(key=jti, value=JTIMapping(jti=jti, upstream_token_id=upstream,
                                                                     created_at=time.time()))
        return SimpleNamespace(access_token=tok)

    async def load(self, token):
        return AccessToken(token=token, client_id="app1", scopes=["read:user"], claims={"sub": "42", "login": "u"})

    monkeypatch.setattr(parent, "exchange_authorization_code", exchange)
    monkeypatch.setattr(parent, "load_access_token", load)


async def issue(prov, monkeypatch, sections, **kw):
    prov._code_store = FakeCodes()
    prov._token_validator = FakeVerifier("42")
    await prov.grants.hold_pending("code:abc", "App One", sections)
    install_parent(monkeypatch, prov, **kw)
    return (await prov.exchange_authorization_code(SimpleNamespace(), SimpleNamespace(code="abc"))).access_token


async def test_token_carries_only_the_granted_sections_and_follows_changes(prov, monkeypatch):
    tok = await issue(prov, monkeypatch, ["01-about-me", "03-education"])
    at = await prov.load_access_token(tok)
    assert at.claims["sections"] == ["01-about-me", "03-education"] and at.claims["app"] == "App One"
    from profile_mcp.grants import app_key
    await prov.grants.update_sections(app_key("app1", CB), ["02-accounts"])
    assert (await prov.load_access_token(tok)).claims["sections"] == ["02-accounts"]  # takes effect immediately


async def test_section_missing_from_the_grant_is_dropped(prov, monkeypatch):
    tok = await issue(prov, monkeypatch, ["01-about-me", "ghost"])
    assert (await prov.load_access_token(tok)).claims["sections"] == ["01-about-me"]


async def test_revoke_cuts_immediately_and_does_not_revive_with_new_consent(prov, monkeypatch):
    tok = await issue(prov, monkeypatch, ["01-about-me"])
    ended = []

    async def end(upstream_token_id):
        ended.append(upstream_token_id)

    prov._end_grant = end
    from profile_mcp.grants import app_key
    assert await prov.revoke_app(app_key("app1", CB)) == 1
    assert ended == ["up1"]
    assert await prov.load_access_token(tok) is None
    await prov.grants.grant("app1", CB, "App One", ["01-about-me"])  # consented again afterwards
    assert await prov.load_access_token(tok) is None  # the old token stays dead


async def test_unbound_token_or_other_host_has_no_access(prov, monkeypatch):
    await issue(prov, monkeypatch, ["01-about-me"])
    # same client_id, different return host = new app: no grant, no new token is issued
    prov._code_store = FakeCodes()

    async def other(key):
        return SimpleNamespace(idp_tokens={"access_token": "t"}, client_id="app1", redirect_uri="https://evil.example/cb", code_challenge=None)

    prov._code_store.get = other
    with pytest.raises(TokenError):
        await prov.exchange_authorization_code(SimpleNamespace(), SimpleNamespace(code="x"))
    # token whose upstream was never bound
    tok2 = prov.jwt_issuer.issue_access_token(client_id="app1", scopes=[], jti="j9", expires_in=60)
    await prov._jti_mapping_store.put(key="j9", value=JTIMapping(jti="j9", upstream_token_id="loose",
                                                                  created_at=time.time()))
    assert await prov.load_access_token(tok2) is None


@pytest.mark.parametrize("sub", ["43", None])
async def test_load_access_token_only_for_the_right_account(prov, monkeypatch, sub):
    async def parent(self, token):
        return None if sub is None else SimpleNamespace(claims={"sub": sub})

    monkeypatch.setattr(OwnerGitHubProvider.__mro__[1], "load_access_token", parent)
    assert await prov.load_access_token("t") is None


def test_consent_never_turned_off(prov):
    assert prov._require_authorization_consent is True


async def test_orphan_binding_does_not_revive_after_reconsent(prov, monkeypatch):
    """A leftover binding (truncated upstream list) does not count for the new grant of the same key."""
    from profile_mcp.grants import _Bind, app_key
    tok = await issue(prov, monkeypatch, ["01-about-me"])
    k = app_key("app1", CB)

    async def end(u):
        return None

    prov._end_grant = end
    await prov.revoke_app(k)
    await prov.grants._binds.put(key="up1", value=_Bind(key=k))  # leftover of the old binding
    await prov.grants.grant("app1", CB, "App One", ["01-about-me"])
    assert await prov.load_access_token(tok) is None


async def test_only_becomes_a_grant_at_the_code_exchange_of_the_right_account(prov, monkeypatch):
    """The consent choice stays pending until the right account exchanges the code."""
    from profile_mcp.grants import app_key
    k = app_key("app1", CB)
    await prov.grants.hold_pending("code:abc", "App One", ["01-about-me"])
    assert await prov.grants.get(k) is None
    prov._code_store = FakeCodes()
    prov._token_validator = FakeVerifier("999")  # another account
    with pytest.raises(TokenError):
        await prov.exchange_authorization_code(SimpleNamespace(), SimpleNamespace(code="abc"))
    assert await prov.grants.get(k) is None  # nothing was granted
    prov._token_validator = FakeVerifier("42")
    install_parent(monkeypatch, prov)
    await prov.exchange_authorization_code(SimpleNamespace(), SimpleNamespace(code="abc"))
    assert (await prov.grants.get(k)).sections == ["01-about-me"]
    prov._code_store = FakeCodes()
    with pytest.raises(TokenError):  # pending is single-use
        await prov.exchange_authorization_code(SimpleNamespace(), SimpleNamespace(code="abc"))


async def test_pending_from_another_flow_does_not_apply_to_this_code(prov, monkeypatch):
    """An attacker approves the screen with someone else's client_id and another code_challenge: the owner's flow is unaffected."""
    prov._code_store = FakeCodes()
    prov._token_validator = FakeVerifier("42")
    await prov.grants.hold_pending("code:other", "X", ["01-about-me"])
    with pytest.raises(TokenError):
        await prov.exchange_authorization_code(SimpleNamespace(), SimpleNamespace(code="abc"))


async def test_only_the_pending_of_the_owners_cookie_reaches_the_code(prov, monkeypatch):
    """The callback only moves the pending entry whose key carries the N from the owner's browser cookie."""
    from starlette.responses import RedirectResponse
    parent = OwnerGitHubProvider.__mro__[1]
    await prov.grants.hold_pending("txn:T:Nowner", "App", ["01-about-me"])
    await prov.grants.hold_pending("txn:T:Nevil", "App", ["01-about-me", "02-accounts", "03-education"])

    async def cb(self, request):
        return RedirectResponse("https://app.example/cb?code=CODE&state=s", status_code=302)

    monkeypatch.setattr(parent, "_handle_idp_callback", cb)
    from profile_mcp.server import _pending_cookie
    req = SimpleNamespace(query_params={"state": "T"}, cookies={_pending_cookie("T"): "Nowner"})
    await prov._handle_idp_callback(req)
    assert (await prov.grants.consume_pending("code:CODE")).sections == ["01-about-me"]
    assert await prov.grants.consume_pending("code:CODE") is None


async def test_callback_without_cookie_or_code_neither_moves_nor_deletes(prov, monkeypatch):
    from starlette.responses import RedirectResponse
    parent = OwnerGitHubProvider.__mro__[1]
    from profile_mcp.server import _pending_cookie
    await prov.grants.hold_pending("txn:T:N", "App", ["01-about-me"])
    target = {"u": "https://app.example/cb?code=C2&state=s"}

    async def cb(self, request):
        return RedirectResponse(target["u"], status_code=302)

    monkeypatch.setattr(parent, "_handle_idp_callback", cb)
    await prov._handle_idp_callback(SimpleNamespace(query_params={"state": "T"}, cookies={}))  # no cookie
    assert await prov.grants.consume_pending("code:C2") is None
    target["u"] = "https://app.example/cb?error=access_denied"
    await prov._handle_idp_callback(SimpleNamespace(query_params={"state": "T"}, cookies={_pending_cookie("T"): "N"}))
    assert (await prov.grants.consume_pending("txn:T:N")) is not None  # not deleted by a callback without a code


async def test_parent_failure_leaves_no_orphan_grant(prov, monkeypatch):
    from profile_mcp.grants import app_key
    prov._code_store = FakeCodes()
    prov._token_validator = FakeVerifier("42")
    await prov.grants.hold_pending("code:abc", "App", ["01-about-me"])

    async def fail(self, client, ac):
        raise TokenError("invalid_grant", "already used")

    monkeypatch.setattr(OwnerGitHubProvider.__mro__[1], "exchange_authorization_code", fail)
    with pytest.raises(TokenError):
        await prov.exchange_authorization_code(SimpleNamespace(), SimpleNamespace(code="abc"))
    assert await prov.grants.get(app_key("app1", CB)) is None
