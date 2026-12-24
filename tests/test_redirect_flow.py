# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Blocked return address is refused AND logged; allowing it lets the NEXT connection through (provider + panel)."""

import re
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import httpx2 as httpx
import pytest
from fastmcp.server.auth.providers.github import GitHubProvider
from key_value.aio.stores.memory import MemoryStore
from mcp.server.auth.provider import RegistrationError
from mcp.shared.auth import OAuthClientInformationFull
from pydantic import AnyUrl
from test_provider import ENV

from profile_mcp.core import ProfileStore
from profile_mcp.panel import Panel, PanelConfig
from profile_mcp.server import DEFAULT_REDIRECT_URIS, build_server, make_provider

NEW = "https://grok.com/oauth/callback"
DESCRIPTIONS = {"01-about-me": {"text": "Basic facts about the owner.", "sensitivity": "low", "attention": False}}


def client(cid="cli-1", uri=NEW, name="Grok"):
    """Build a client registration with one return address."""
    return OAuthClientInformationFull(
        client_id=cid, redirect_uris=[AnyUrl(uri)], client_name=name, token_endpoint_auth_method="none"
    )


@pytest.fixture
async def stack(dirs):
    """Build a provider and a server with the panel and redirect management; return the provider and the ASGI app."""
    profile, proposals = dirs
    store = ProfileStore(profile, proposals)
    prov = make_provider(ENV, store.list_sections, storage=MemoryStore(), descriptions=DESCRIPTIONS)

    async def exchange(cid, secret, code, redirect):
        """Accept any panel login code as the owner's account."""
        return "42"

    panel = Panel(
        PanelConfig(
            base_url="https://example.com",
            secret_key=ENV["PROFILE_JWT_SIGNING_KEY"],
            client_id="cid",
            client_secret="secret",
            allowed_id="42",
            grants=prov.grants,
            valid_sections=store.list_sections,
            revoke=prov.revoke_app,
            exchange=exchange,
            redirects=prov.redirects,
            apply=prov.sync_redirects,
            descriptions=prov._descriptions,
        )
    )
    srv = build_server(store, prov, "42", grants=prov.grants, panel=panel)
    return prov, srv.http_app(path="/mcp")


# Panel helpers (same flow as the panel tests: own GitHub login, then the page with its CSRF token).
def http(app):
    """Return an HTTP client wired straight to the ASGI app."""
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://example.com")


async def enter(c):
    """Log in to the panel; return the page and its CSRF token."""
    r = await c.get("/panel")
    assert r.status_code == 302 and r.headers["location"].startswith("https://github.com/login/oauth/authorize")
    q = parse_qs(urlparse(r.headers["location"]).query)
    r = await c.get("/auth/callback/panel", params={"code": "ok", "state": q["state"][0]})
    assert r.status_code == 302
    p = await c.get("/panel")
    assert p.status_code == 200
    return p, re.search(r'name="csrf" value="([0-9a-f]+)"', p.text).group(1)


async def test_unreleased_redirect_is_refused_and_shows_up_in_the_attempts(stack):
    """Refuse a registration with an unreleased return address and list it as an attempt."""
    prov, _ = stack
    with pytest.raises(RegistrationError):
        await prov.register_client(client())
    ts = await prov.redirects.attempts()
    assert [(t.uri, t.host, t.client_id, t.name) for t in ts] == [(NEW, "grok.com", "cli-1", "Grok")]
    assert await prov.get_client("cli-1") is None  # refused = not left registered


async def test_allowing_lets_the_next_connection_through_and_removing_blocks_again(stack):
    """Let the next connection through after allow and block it again after remove."""
    prov, _ = stack
    with pytest.raises(RegistrationError):
        await prov.register_client(client())
    await prov.redirects.allow(NEW)
    await prov.sync_redirects()
    await prov.register_client(client())  # now it passes
    assert (await prov.get_client("cli-1")) is not None
    assert await prov.redirects.remove(NEW)
    await prov.sync_redirects()
    with pytest.raises(RegistrationError):
        await prov.register_client(client("cli-2"))


async def test_without_calling_sync_the_registration_itself_sees_the_new_list(stack):
    """Re-read the allowed list at registration, without an explicit sync."""
    prov, _ = stack
    await prov.redirects.allow(NEW)  # only wrote to storage; the provider re-reads on register
    await prov.register_client(client())


async def test_only_adds_never_removes_the_fixed_ones(stack):
    """Add allowed addresses to the fixed ones on sync and never drop a fixed one."""
    prov, _ = stack
    await prov.redirects.allow(NEW)
    await prov.sync_redirects()
    live = prov._allowed_client_redirect_uris
    assert (
        list(DEFAULT_REDIRECT_URIS) == live[: len(DEFAULT_REDIRECT_URIS)] and NEW in live and "*" not in "".join(live)
    )
    await prov.redirects.remove(NEW)
    await prov.sync_redirects()
    assert prov._allowed_client_redirect_uris == list(DEFAULT_REDIRECT_URIS)


async def test_fixed_redirect_keeps_passing_without_becoming_an_attempt(stack):
    """Register a fixed return address without recording an attempt."""
    prov, _ = stack
    await prov.register_client(client("cli-f", "https://claude.ai/api/mcp/auth_callback", "Claude"))
    assert await prov.redirects.attempts() == []


async def test_invalid_address_is_refused_and_does_not_become_an_attempt(stack):
    """Refuse an invalid address and record no attempt for it."""
    prov, _ = stack
    for u in ("http://evil.example/cb", "https://a.example/cb#x"):
        with pytest.raises(RegistrationError):
            await prov.register_client(client("x", u))
    assert await prov.redirects.attempts() == []


async def test_cimd_with_a_blocked_redirect_becomes_an_attempt(stack, monkeypatch):
    """Record each blocked return address of a client-metadata document as an attempt."""
    prov, _ = stack
    doc = SimpleNamespace(redirect_uris=[NEW, "https://grok.com/other", "http://localhost:*/cb"])

    async def fake(self, client_id):
        """Return a client whose metadata document lists the blocked addresses."""
        return SimpleNamespace(cimd_document=doc, client_name="Grok CIMD")

    monkeypatch.setattr(GitHubProvider, "get_client", fake)
    await prov.get_client("https://grok.com/client.json")
    ts = await prov.redirects.attempts()
    assert {(t.uri, t.client_id, t.name) for t in ts} == {
        (NEW, "https://grok.com/client.json", "Grok CIMD"),
        ("https://grok.com/other", "https://grok.com/client.json", "Grok CIMD"),
    }


async def test_cimd_with_some_allowed_address_makes_no_noise(stack, monkeypatch):
    """Record nothing when the client-metadata document lists an allowed address."""
    prov, _ = stack
    doc = SimpleNamespace(redirect_uris=[NEW, "https://claude.ai/api/mcp/auth_callback"])

    async def fake(self, client_id):
        """Return a client whose metadata document lists an allowed address."""
        return SimpleNamespace(cimd_document=doc, client_name="Claude")

    monkeypatch.setattr(GitHubProvider, "get_client", fake)
    await prov.get_client("https://claude.ai/oauth/mcp-oauth-client-metadata")
    assert await prov.redirects.attempts() == []


async def test_dcr_client_without_cimd_makes_no_attempt_in_get_client(stack):
    """Record no attempt when the client has no metadata document."""
    prov, _ = stack
    assert await prov.get_client("does-not-exist") is None
    assert await prov.redirects.attempts() == []


# ---- panel ----
def csrf_of(html):
    """Extract the CSRF token from a panel page."""
    return re.search(r'name="csrf" value="([0-9a-f]+)"', html).group(1)


async def test_panel_lists_the_attempt_with_the_domain_highlighted_and_escapes_the_name(stack):
    """List an attempt in the panel with its domain highlighted and its name HTML-escaped."""
    prov, app = stack
    with pytest.raises(RegistrationError):
        await prov.register_client(client(name="<script>alert(1)</script>"))
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            p, _ = await enter(c)
    assert "Apps waiting for approval" in p.text and "<strong>grok.com</strong>" in p.text
    assert NEW in p.text and "&lt;script&gt;" in p.text and "<script>" not in p.text
    assert "not verified" in p.text


async def test_panel_preview_shows_the_domain_and_does_not_store_only_allow_stores(stack):
    """Preview an attempt's domain without storing it; store it only on allow."""
    prov, app = stack
    with pytest.raises(RegistrationError):
        await prov.register_client(client())
    tid = (await prov.redirects.attempts())[0].id
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await enter(c)
            r = await c.post("/panel/redirects/preview", data={"csrf": csrf, "id": tid})
            assert r.status_code == 200 and "<strong>grok.com</strong>" in r.text and NEW in r.text
            assert await prov.redirects.allowed() == []  # preview does not store
            r = await c.post("/panel/redirects/allow", data={"csrf": csrf, "uri": NEW})
            assert r.status_code == 303
            p = await c.get("/panel")
            assert "No blocked attempts" in p.text and "Addresses you allowed" in p.text
    await prov.register_client(client())  # next connection passes


async def test_panel_pasting_an_address_by_hand_and_invalid_ones_refused(stack):
    """Preview a pasted address and refuse invalid ones on both preview and allow."""
    prov, app = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await enter(c)
            ok = await c.post("/panel/redirects/preview", data={"csrf": csrf, "uri": "https://new.example/cb"})
            assert ok.status_code == 200 and "new.example" in ok.text
            for bad in (
                "http://evil.example/cb",
                "https://*.example.com/cb",
                "https://a.example/cb#f",
                "javascript:1",
                "",
            ):
                for route in ("preview", "allow"):
                    r = await c.post(f"/panel/redirects/{route}", data={"csrf": csrf, "uri": bad})
                    assert r.status_code == 400, (route, bad)
    assert await prov.redirects.allowed() == []


async def test_panel_dismiss_and_remove(stack):
    """Dismiss an attempt and remove an allowed address from the panel."""
    prov, app = stack
    with pytest.raises(RegistrationError):
        await prov.register_client(client())
    await prov.redirects.allow("https://other.example/cb")
    tid = (await prov.redirects.attempts())[0].id
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await enter(c)
            assert (await c.post("/panel/redirects/dismiss", data={"csrf": csrf, "id": tid})).status_code == 303
            assert await prov.redirects.attempts() == []
            assert (
                await c.post("/panel/redirects/remove", data={"csrf": csrf, "uri": "https://other.example/cb"})
            ).status_code == 303
            assert await prov.redirects.allowed() == []


@pytest.mark.parametrize(
    "route,data",
    [
        ("preview", {"uri": "https://new.example/cb"}),
        ("allow", {"uri": "https://new.example/cb"}),
        ("dismiss", {"id": "x"}),
        ("remove", {"uri": "https://new.example/cb"}),
    ],
)
async def test_without_login_cannot_see_or_allow(stack, route, data):
    """Refuse a redirect-page POST without a login and show no attempts."""
    prov, app = stack
    with pytest.raises(RegistrationError):
        await prov.register_client(client())
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r = await c.get("/panel")
            assert r.status_code == 302 and "grok.com" not in r.text  # not even the list shows
            r = await c.post(f"/panel/redirects/{route}", data={"csrf": "anything", **data})
            assert r.status_code == 403
    assert await prov.redirects.allowed() == [] and len(await prov.redirects.attempts()) == 1


@pytest.mark.parametrize("route", ["preview", "allow", "dismiss", "remove"])
async def test_csrf_and_origin_required(stack, route):
    """Refuse a redirect-page POST with a wrong or missing CSRF token or a foreign origin."""
    prov, app = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await enter(c)
            data = {"uri": "https://new.example/cb", "id": "x"}
            assert (await c.post(f"/panel/redirects/{route}", data={"csrf": "wrong", **data})).status_code == 403
            assert (await c.post(f"/panel/redirects/{route}", data={**data})).status_code == 403
            r = await c.post(
                f"/panel/redirects/{route}", data={"csrf": csrf, **data}, headers={"origin": "https://evil.example"}
            )
            assert r.status_code == 403
    assert await prov.redirects.allowed() == []


async def test_panel_shows_a_description_per_section(stack):
    """Show a description for each section in the panel."""
    prov, app = stack
    await prov.grants.grant("app1", "https://app.example/cb", "App", ["01-about-me"])
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            p, _ = await enter(c)
    assert "Sensitivity:" in p.text


async def test_real_blocked_post_register_becomes_an_attempt_and_allowed_passes(stack):
    """Record a blocked ``/register`` call as an attempt and accept it once the address is allowed."""
    prov, app = stack
    body = {
        "client_name": "Grok",
        "redirect_uris": [NEW],
        "token_endpoint_auth_method": "none",
        "grant_types": ["authorization_code", "refresh_token"],
        "response_types": ["code"],
    }
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r = await c.post("/register", json=body)
            assert r.status_code == 400 and r.json()["error"] == "invalid_redirect_uri"
            ts = await prov.redirects.attempts()
            assert [(t.uri, t.name) for t in ts] == [(NEW, "Grok")]
            await prov.redirects.allow(NEW)
            r = await c.post("/register", json=body)
            assert r.status_code == 201, r.text


async def test_removing_cuts_the_authorize_of_an_already_registered_client(stack):
    """Check that the sync inside get_client is the only line that guarantees the removal."""
    from mcp.shared.auth import InvalidRedirectUriError

    prov, _ = stack
    await prov.redirects.allow(NEW)
    await prov.register_client(client())
    c = await prov.get_client("cli-1")
    assert str(c.validate_redirect_uri(AnyUrl(NEW))) == NEW
    await prov.redirects.remove(NEW)
    c = await prov.get_client("cli-1")  # the SDK's /authorize always goes through here before validating
    with pytest.raises(InvalidRedirectUriError):
        c.validate_redirect_uri(AnyUrl(NEW))


async def test_live_list_is_the_same_reference_for_the_provider_and_cimd(stack):
    """Check that replacing the list instead of mutating it in place would leave CIMD with the old list."""
    prov, _ = stack
    live = prov._allowed_client_redirect_uris
    assert prov._cimd_manager.allowed_redirect_uri_patterns is live
    await prov.redirects.allow(NEW)
    await prov.sync_redirects()
    assert prov._allowed_client_redirect_uris is live and prov._cimd_manager.allowed_redirect_uri_patterns is live
    assert NEW in prov._cimd_manager.allowed_redirect_uri_patterns


async def test_failure_in_the_redirect_state_does_not_break_login_of_the_fixed_ones(stack, monkeypatch):
    """Keep the fixed return addresses working when the redirect state fails to load."""
    prov, _ = stack
    await prov.redirects.allow(NEW)
    await prov.sync_redirects()

    async def boom(*a, **k):
        """Fail as corrupted storage would."""
        raise RuntimeError("corrupted state")

    monkeypatch.setattr(prov.redirects, "allowed", boom)
    monkeypatch.setattr(prov.redirects, "record_attempt", boom)
    await prov.register_client(client("cli-f", "https://claude.ai/api/mcp/auth_callback", "Claude"))  # fixed passes
    assert (await prov.get_client("cli-f")) is not None
    assert prov._allowed_client_redirect_uris == list(DEFAULT_REDIRECT_URIS)  # falls back to the fixed ones only
    with pytest.raises(RegistrationError):  # blocked stays blocked, no 500 caused by the registration
        await prov.register_client(client("cli-x", "https://other.example/cb"))


async def test_an_older_sync_does_not_revive_a_removed_address(stack, monkeypatch):
    """Keep a slow, older sync from restoring an address removed in the meantime."""
    import asyncio

    prov, _ = stack
    await prov.redirects.allow(NEW)
    orig = prov.redirects.allowed
    release = asyncio.Event()

    async def slow():
        """Read the allowed list, then wait to be released."""
        r = await orig()  # read the state WITH the address
        await release.wait()  # and got suspended
        return r

    monkeypatch.setattr(prov.redirects, "allowed", slow)
    old = asyncio.create_task(prov.sync_redirects())
    await asyncio.sleep(0)
    monkeypatch.setattr(prov.redirects, "allowed", orig)
    await prov.redirects.remove(NEW)
    await prov.sync_redirects()  # the newer one, already without the address
    release.set()
    await old
    assert NEW not in prov._allowed_client_redirect_uris


async def test_panel_shows_the_cimd_document_host_full_list_and_dismisses_all(stack):
    """Show the metadata document host, flag a full list and dismiss all attempts at once."""
    from profile_mcp.redirects import MAX_ATTEMPTS

    prov, app = stack
    await prov.redirects.record_attempt("https://real.example/cb", "https://docs.real.example/client.json", "Claude")
    for i in range(MAX_ATTEMPTS):
        await prov.redirects.record_attempt(f"https://spam{i}.example/cb", "u", "Claude")
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            p, csrf = await enter(c)
            assert "App document hosted at: <strong>docs.real.example</strong>" in p.text
            assert "Address: <code>https://real.example/cb</code>" in p.text
            assert "List full" in p.text and "Attempts:" not in p.text
            r = await c.post("/panel/redirects/dismiss", data={"csrf": csrf, "all": "1"})
            assert r.status_code == 303
    assert await prov.redirects.attempts() == []


async def test_preview_warns_when_there_is_a_query_and_that_it_applies_to_any_app(stack):
    """Warn that a query string applies to any app, and only when the address has one."""
    prov, app = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await enter(c)
            r = await c.post("/panel/redirects/preview", data={"csrf": csrf, "uri": "https://new.example/cb?x=1"})
            assert "ANY app" in r.text and "parameters (?)" in r.text
            r = await c.post("/panel/redirects/preview", data={"csrf": csrf, "uri": "https://new.example/cb"})
            assert "parameters (?)" not in r.text


async def test_allowed_app_still_goes_through_consent_and_gains_no_section(stack):
    """Check that allowing the redirect grants nothing; without a grant no token is issued and no access exists."""
    prov, _ = stack
    await prov.redirects.allow(NEW)
    await prov.register_client(client())
    assert await prov.grants.list_all() == []  # register + allow does not create a grant
    assert prov._require_authorization_consent is True


async def test_http_authorize_of_a_registered_client_with_a_removed_redirect_is_refused(stack):
    """Through the real /authorize route (not just get_client). Allowed passes; removed is refused and creates no transaction."""
    prov, app = stack
    body = {
        "client_name": "Grok",
        "redirect_uris": [NEW],
        "token_endpoint_auth_method": "none",
        "grant_types": ["authorization_code"],
        "response_types": ["code"],
    }
    q = {
        "response_type": "code",
        "redirect_uri": NEW,
        "state": "s",
        "code_challenge": "x" * 43,
        "code_challenge_method": "S256",
    }
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            await prov.redirects.allow(NEW)
            r = await c.post("/register", json=body)
            assert r.status_code == 201, r.text
            q["client_id"] = r.json()["client_id"]
            r = await c.get("/authorize", params=q)
            assert r.status_code == 302 and "/consent" in r.headers["location"], (r.status_code, r.text[:200])
            await prov.redirects.remove(NEW)
            r = await c.get("/authorize", params=q)
            assert r.status_code == 400, (r.status_code, r.headers.get("location"))
            assert "consent" not in r.headers.get("location", "")


async def test_dark_theme_on_the_redirect_page(stack):
    """Serve the redirect page in a dark color scheme with no script."""
    _, app = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await enter(c)
            r = await c.post("/panel/redirects/preview", data={"csrf": csrf, "uri": "https://new.example/cb"})
            assert r.status_code == 200 and "color-scheme:dark" in r.text and "<script" not in r.text
