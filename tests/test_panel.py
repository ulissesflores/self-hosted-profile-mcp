# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Web panel at /panel: own GitHub login, owner id only, CSRF, change sections, revoke, accesses."""

import re
from urllib.parse import parse_qs, urlparse

import httpx2 as httpx
import pytest
from key_value.aio.stores.memory import MemoryStore

import profile_mcp.panel as P
from profile_mcp.core import ProfileStore
from profile_mcp.grants import app_key
from profile_mcp.panel import Panel, PanelConfig
from profile_mcp.server import build_server, make_provider

ENV = {
    "PROFILE_GITHUB_CLIENT_ID": "id",
    "PROFILE_GITHUB_CLIENT_SECRET": "secret",
    "PROFILE_BASE_URL": "https://example.com",
    "PROFILE_JWT_SIGNING_KEY": "k" * 40,
    "PROFILE_OWNER_GITHUB_ID": "42",
}

CB = "https://app.example/cb"


@pytest.fixture
async def stack(dirs):
    """Build a server with the panel mounted and one granted app; return the provider, the ASGI app and the mutable GitHub account id."""
    profile, proposals = dirs
    store = ProfileStore(profile, proposals)
    prov = make_provider(ENV, store.list_sections, storage=MemoryStore())
    who = {"id": "42"}

    async def exchange(cid, secret, code, redirect):
        """Fake the GitHub code exchange: refuse the code ``bad``, else return the current test account id."""
        assert redirect == "https://example.com/auth/callback/panel"
        return None if code == "bad" else who["id"]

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
        )
    )
    srv = build_server(store, prov, "42", grants=prov.grants, panel=panel)
    await prov.grants.grant("app1", CB, "App <b>One</b>", ["01-about-me"])
    return prov, srv.http_app(path="/mcp"), who


def http(app):
    """Return an HTTP client wired straight to the ASGI app."""
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://example.com")


async def login(c, code="ok"):
    """Start the panel login and finish it at the callback with the given code."""
    r = await c.get("/panel")
    assert r.status_code == 302 and r.headers["location"].startswith("https://github.com/login/oauth/authorize")
    q = parse_qs(urlparse(r.headers["location"]).query)
    assert q["redirect_uri"] == ["https://example.com/auth/callback/panel"] and "scope" not in q
    return await c.get("/auth/callback/panel", params={"code": code, "state": q["state"][0]})


async def sign_in(c):
    """Log in as the owner; return the panel page and its CSRF token."""
    r = await login(c)
    assert r.status_code == 302
    p = await c.get("/panel")
    assert p.status_code == 200
    return p, re.search(r'name="csrf" value="([0-9a-f]+)"', p.text).group(1)


async def test_no_session_goes_to_github_and_shows_nothing(stack):
    """Send a visitor without a session to GitHub and show no app data."""
    _, app, _ = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r = await c.get("/panel")
    assert r.status_code == 302 and "app1" not in r.text


async def test_different_account_refused(stack):
    """Refuse a login from any account but the owner's."""
    _, app, who = stack
    who["id"] = "999"
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r = await login(c)
            assert r.status_code == 403
            assert (await c.get("/panel")).status_code == 302  # still no session


async def test_failed_exchange_refused_and_forged_state_refused(stack):
    """Refuse a failed code exchange, a forged state and a callback without a state cookie."""
    _, app, _ = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            assert (await login(c, code="bad")).status_code == 403
        async with http(app) as c:
            await c.get("/panel")
            r = await c.get("/auth/callback/panel", params={"code": "ok", "state": "forged"})
            assert r.status_code == 400
        async with http(app) as c:  # without going through the start: no state cookie
            r = await c.get("/auth/callback/panel", params={"code": "ok", "state": "x"})
            assert r.status_code == 400


async def test_page_lists_app_escapes_name_and_has_safe_headers(stack):
    """List the app with its name HTML-escaped and send CSP and no-store headers."""
    _, app, _ = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            p, _ = await sign_in(c)
    assert "&lt;b&gt;One" in p.text and "<b>One</b>" not in p.text
    assert "app.example" in p.text and "never" in p.text
    assert "default-src 'none'" in p.headers["content-security-policy"]
    assert p.headers["cache-control"] == "no-store"


async def test_changing_sections_applies_immediately_and_ignores_invalid_names(stack):
    """Apply a section change at once and ignore names outside the section list."""
    prov, app, _ = stack
    k = app_key("app1", CB)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await sign_in(c)
            r = await c.post(
                "/panel/sections",
                data={"csrf": csrf, "key": k, "sec": ["02-accounts", "secrets"]},
                headers={"Origin": "https://example.com"},
            )
    assert r.status_code == 303
    assert (await prov.grants.get(k)).sections == ["02-accounts"]


async def test_revoke_deletes_and_ends_grants(stack):
    """Delete the grant on revoke and end the upstream token bound to it."""
    prov, app, _ = stack
    k = app_key("app1", CB)
    await prov.grants.bind("up1", k)
    ended = []

    async def end(u):
        """Record the upstream token id instead of ending it."""
        ended.append(u)

    prov._end_grant = end
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await sign_in(c)
            r = await c.post("/panel/revoke", data={"csrf": csrf, "key": k})
    assert r.status_code == 303 and ended == ["up1"]
    assert await prov.grants.get(k) is None and await prov.grants.key_for_upstream("up1") is None


@pytest.mark.parametrize("route", ["/panel/sections", "/panel/revoke", "/panel/logout"])
async def test_post_without_session_or_csrf_or_wrong_origin_refused(stack, route):
    """Refuse a panel POST with no session, a wrong CSRF token or a foreign Origin, and leave the grant intact."""
    prov, app, _ = stack
    k = app_key("app1", CB)
    async with app.router.lifespan_context(app):
        async with http(app) as c:  # no session
            bare = await c.post(route, data={"csrf": "x", "key": k})
            assert bare.status_code == (303 if route.endswith("logout") else 403)  # logout without session is harmless
        async with http(app) as c:
            _, csrf = await sign_in(c)
            wrong = await c.post(route, data={"csrf": "wrong", "key": k})
            r = await c.post(route, data={"csrf": csrf, "key": k}, headers={"Origin": "https://evil.example"})
            if route != "/panel/logout":
                assert wrong.status_code == 403 and r.status_code == 403
    if route != "/panel/logout":
        assert await prov.grants.get(k) is not None  # nothing changed


async def test_tampered_or_expired_cookie_is_invalid(stack, monkeypatch):
    """Treat a forged or expired session cookie as no session."""
    _, app, _ = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            c.cookies.set("__Host-profile_panel", "9999999999:abc.deadbeef", domain="example.com")
            assert (await c.get("/panel")).status_code == 302
        async with http(app) as c:
            await sign_in(c)
            monkeypatch.setattr(P.time, "time", lambda: 9e12)
            assert (await c.get("/panel")).status_code == 302


async def test_logout_ends_the_session(stack):
    """End the session on logout."""
    _, app, _ = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await sign_in(c)
            await c.post("/panel/logout", data={"csrf": csrf})
            assert (await c.get("/panel")).status_code == 302


async def test_dark_theme_in_the_panel(stack):
    """Serve the panel in a dark color scheme with no script."""
    _, app, _ = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            p, _ = await sign_in(c)
            assert "color-scheme:dark" in p.text and "#0f1115" in p.text and "<script" not in p.text
