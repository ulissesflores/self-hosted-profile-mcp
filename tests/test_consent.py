# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Consent screen: per-section checkboxes (all unticked) and a grant per app + domain."""

import re
import time
from urllib.parse import parse_qs, urlparse

import httpx2 as httpx
import pytest
from fastmcp.server.auth.oauth_proxy.models import OAuthTransaction
from key_value.aio.stores.memory import MemoryStore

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
SAME_ORIGIN = {"Sec-Fetch-Site": "same-origin"}  # what a browser sends on a click inside this server's own page


DESCRIPTIONS = {"01-about-me": {"text": "SECRET-DESCRIPTION-ABOUT", "sensitivity": "high", "attention": True}}


@pytest.fixture
async def stack(dirs):
    """Build a server with the panel and described sections; the test account id is kept on ``app.state.who``."""
    profile, proposals = dirs
    store = ProfileStore(profile, proposals)
    prov = make_provider(ENV, store.list_sections, storage=MemoryStore(), descriptions=DESCRIPTIONS)
    who = {"id": "42"}

    async def exchange(cid, secret, code, redirect):
        """Fake the GitHub code exchange: refuse the code ``bad``, else return the current test account id."""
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
            descriptions=DESCRIPTIONS,
        )
    )
    srv = build_server(store, prov, "42", grants=prov.grants, panel=panel)
    app = srv.http_app(path="/mcp")
    app.state.who = who
    return prov, app


async def new_txn(prov, client_id="app1", cb=CB, txn_id="t1"):
    """Store a pending OAuth transaction for an app and its return address."""
    await prov._transaction_store.put(
        key=txn_id,
        value=OAuthTransaction(
            txn_id=txn_id,
            client_id=client_id,
            client_redirect_uri=cb,
            client_state="s",
            code_challenge=None,
            code_challenge_method="S256",
            scopes=["read:user"],
            created_at=time.time(),
        ),
        ttl=900,
    )


def http(app):
    """Return an HTTP client wired straight to the ASGI app."""
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://example.com")


async def owner_login(c, txn="t1", code="ok"):
    """Follow the consent screen's sign-in link: log in as the owner on GitHub, then return to /consent."""
    r = await c.get("/panel", params={"consent": txn}, headers=SAME_ORIGIN)
    assert r.status_code == 302 and r.headers["location"].startswith("https://github.com/login/oauth/authorize")
    state = parse_qs(urlparse(r.headers["location"]).query)["state"][0]
    return await c.get("/auth/callback/panel", params={"code": code, "state": state})


async def open_consent(c, txn="t1"):
    """Sign in as the owner and open the consent screen; return the response and its CSRF token."""
    back = await owner_login(c, txn)
    assert back.status_code == 302 and back.headers["location"] == f"https://example.com/consent?txn_id={txn}"
    r = await c.get("/consent", params={"txn_id": txn})
    assert r.status_code == 200
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    return r, csrf


SECTION_LEAKS = ("01-about-me", "02-accounts", "03-education", "SECRET-DESCRIPTION-ABOUT", 'name="sec"', "checkbox")


async def test_before_the_owner_signs_in_no_section_is_drawn(stack):
    """/authorize -> /consent without a login: app name and return domain only, never a section or description."""
    prov, app = stack
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r = await c.get("/consent", params={"txn_id": "t1"})
    assert r.status_code == 200
    assert "app.example" in r.text and "app1" in r.text
    assert not [leak for leak in SECTION_LEAKS if leak in r.text]
    assert 'href="/panel?consent=t1"' in r.text


async def test_unknown_or_expired_request_shows_nothing(stack):
    """Answer 400 for an unknown or missing transaction id and show no section."""
    _, app = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            for q in ({"txn_id": "nope"}, {}):
                r = await c.get("/consent", params=q)
                assert r.status_code == 400
                assert not [leak for leak in SECTION_LEAKS if leak in r.text]


async def test_a_different_github_account_never_sees_the_sections(stack):
    """Keep the sections hidden from a GitHub account that is not the owner's."""
    prov, app = stack
    await new_txn(prov)
    app.state.who["id"] = "999"
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            back = await owner_login(c)
            assert back.status_code == 403
            r = await c.get("/consent", params={"txn_id": "t1"})
    assert r.status_code == 200 and 'href="/panel?consent=t1"' in r.text  # still the sign-in page
    assert not [leak for leak in SECTION_LEAKS if leak in r.text]


async def test_approving_without_the_owner_session_is_refused(stack):
    """A valid consent form (real CSRF token) posted after the owner session is gone stores nothing."""
    prov, app = stack
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await open_consent(c)
            c.cookies.delete("__Host-profile_panel")  # the session ended between the screen and the click
            r = await c.post(
                "/consent", data={"txn_id": "t1", "csrf_token": csrf, "action": "approve", "sec": ["01-about-me"]}
            )
    assert r.status_code == 403 and "Sign in required" in r.text
    assert not [k for k in r.cookies if k.startswith("__Host-profile_pend_")]
    assert await prov.grants.get(app_key("app1", CB)) is None


async def test_sign_in_link_cannot_be_turned_into_a_redirect_elsewhere(stack):
    """The return target is a transaction id from a closed pattern; anything else falls back to the panel."""
    _, app = stack
    async with app.router.lifespan_context(app):
        for evil in ("//evil.example/x", "https://evil.example", "t1&x=y", "a" * 200):
            async with http(app) as c:  # a fresh browser each time: no session yet
                r = await c.get("/panel", params={"consent": evil}, headers=SAME_ORIGIN)
                state = parse_qs(urlparse(r.headers["location"]).query)["state"][0]
                back = await c.get("/auth/callback/panel", params={"code": "ok", "state": state})
                assert back.status_code == 302 and back.headers["location"] == "https://example.com/panel", evil


async def test_unexpected_framework_page_fails_closed(stack, monkeypatch):
    """If FastMCP's screen changes shape, the owner gets an error, never a page that skips the boxes."""
    from fastmcp.server.auth.providers.github import GitHubProvider
    from starlette.responses import HTMLResponse

    async def changed(self, request):
        """Return a replacement consent page that has no section boxes."""
        return HTMLResponse("<html><head></head><body>a new screen with a single Approve button</body></html>")

    prov, app = stack
    await new_txn(prov)
    monkeypatch.setattr(GitHubProvider, "_show_consent_page", changed)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            await owner_login(c)
            r = await c.get("/consent", params={"txn_id": "t1"})
    assert r.status_code == 500 and "Approve" not in r.text and "Consent screen unavailable" in r.text


async def test_a_request_that_expires_while_the_page_is_built_fails_closed(stack, monkeypatch):
    """If the pending request is gone once FastMCP has drawn its page, answer an error, not that page without boxes."""
    from fastmcp.server.auth.providers.github import GitHubProvider

    real = GitHubProvider._show_consent_page
    drawn = []

    async def expires(self, request):
        """Draw the framework's real page and then lose the pending request, as an expiry at that instant would."""
        resp = await real(self, request)
        drawn.append(resp.body.decode())
        await self._transaction_store.delete(key="t1")
        return resp

    prov, app = stack
    await new_txn(prov)
    monkeypatch.setattr(GitHubProvider, "_show_consent_page", expires)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            await owner_login(c)
            r = await c.get("/consent", params={"txn_id": "t1"})
    assert 'value="approve"' in drawn[0]  # the page that must not get out was really there
    assert r.status_code == 400 and 'value="approve"' not in r.text and "expired" in r.text


async def test_page_has_unticked_boxes_and_domain(stack):
    """Draw every section box unticked and show the return domain."""
    prov, app = stack
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r, _ = await open_consent(c)
    assert r.text.count('type="checkbox"') == 3
    assert "checked" not in re.sub(r"<style.*?</style>", "", r.text, flags=re.S).split("fieldset")[1]
    # inside this project's own block: the framework's page also prints the return address
    assert "Return domain: <strong>app.example</strong>" in r.text.split("<fieldset")[1] and "01-about-me" in r.text


async def test_approve_only_leaves_pending_without_granting(stack):
    """Keep the approved sections pending without a grant, ignoring names outside the section list."""
    prov, app = stack
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await open_consent(c)
            r = await c.post(
                "/consent",
                data={
                    "txn_id": "t1",
                    "csrf_token": csrf,
                    "action": "approve",
                    "sec": ["01-about-me", "03-education", "secrets", "../x"],
                },
            )
    assert r.status_code == 302 and "github.com" in r.headers["location"]
    assert await prov.grants.get(app_key("app1", CB)) is None  # without the owner's login, nothing is granted
    n = [v for k, v in r.cookies.items() if k.startswith("__Host-profile_pend_")][0]  # only the approving browser
    p = await prov.grants.consume_pending(f"txn:t1:{n}")
    assert p.sections == ["01-about-me", "03-education"]  # names outside the closed list are ignored


async def test_zero_boxes_does_not_connect(stack):
    """Refuse an approval with no box ticked."""
    prov, app = stack
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await open_consent(c)
            r = await c.post("/consent", data={"txn_id": "t1", "csrf_token": csrf, "action": "approve"})
    assert r.status_code == 400
    assert await prov.grants.get(app_key("app1", CB)) is None


async def test_deny_stores_nothing(stack):
    """Redirect a denial back to the app and store nothing."""
    prov, app = stack
    cb = "https://claude.ai/api/mcp/auth_callback"  # allowed return address: denial redirects back to the app
    await new_txn(prov, cb=cb)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await open_consent(c)
            r = await c.post(
                "/consent", data={"txn_id": "t1", "csrf_token": csrf, "action": "deny", "sec": ["01-about-me"]}
            )
    assert r.status_code == 302 and "error=access_denied" in r.headers["location"]
    assert await prov.grants.get(app_key("app1", cb)) is None


async def test_invalid_csrf_stores_nothing(stack):
    """Refuse, and store nothing for, a forged token and a real token sent by a browser that never got its cookie.

    The framework checks the token and then the cookie that came with it. The two answers differ (400 and 403), so
    neither check can hide the absence of the other.
    """
    prov, app = stack
    await new_txn(prov)
    form = {"txn_id": "t1", "action": "approve", "sec": ["01-about-me"]}
    async with app.router.lifespan_context(app):
        async with http(app) as c, http(app) as victim:
            _, csrf = await open_consent(c)
            forged = await c.post("/consent", data={**form, "csrf_token": "forged"})
            await owner_login(victim)  # an owner session, but this browser never opened the consent page
            crossed = await victim.post("/consent", data={**form, "csrf_token": csrf})
            control = await c.post("/consent", data={**form, "csrf_token": csrf})
    assert (forged.status_code, crossed.status_code, control.status_code) == (400, 403, 302)
    for r in (forged, crossed):
        assert not [k for k in r.cookies if k.startswith("__Host-profile_pend_")]
    assert await prov.grants.get(app_key("app1", CB)) is None


async def test_new_domain_is_a_new_app_and_comes_back_unticked(stack):
    """Treat a new return domain as a new app with every box unticked."""
    prov, app = stack
    await prov.grants.grant("app1", CB, "App", ["01-about-me"])
    await new_txn(prov, cb="https://other.example/cb", txn_id="t2")
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r, _ = await open_consent(c, "t2")
    assert "other.example" in r.text and " checked" not in r.text.split("<fieldset")[1]
    assert await prov.grants.get(app_key("app1", "https://other.example/cb")) is None


async def test_reconsent_is_never_pre_ticked_nor_reveals_the_grant(stack):
    """Leave the boxes unticked on re-consent and do not reveal the existing grant."""
    prov, app = stack
    await prov.grants.grant("app1", CB, "App", ["03-education"])
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r, _ = await open_consent(c)
    assert " checked" not in r.text.split("<fieldset")[1]


async def test_declared_name_is_escaped(stack):
    """Escape the declared app name in the page."""
    prov, app = stack
    await new_txn(prov, client_id='"><script>alert(1)</script>')
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r, _ = await open_consent(c)
    assert "<script>alert(1)</script>" not in r.text


async def test_reapproval_by_another_browser_does_not_touch_the_owners_pending(stack):
    """Even two signed-in browsers get different secrets N and keys: the pending choice stays with its browser."""
    prov, app = stack
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as owner, http(app) as rogue:
            _, c1 = await open_consent(owner)
            r1 = await owner.post(
                "/consent", data={"txn_id": "t1", "csrf_token": c1, "action": "approve", "sec": ["01-about-me"]}
            )
            _, c2 = await open_consent(rogue)
            r2 = await rogue.post(
                "/consent",
                data={
                    "txn_id": "t1",
                    "csrf_token": c2,
                    "action": "approve",
                    "sec": ["01-about-me", "02-accounts", "03-education"],
                },
            )
    n1 = [v for k, v in r1.cookies.items() if k.startswith("__Host-profile_pend_")][0]
    n2 = [v for k, v in r2.cookies.items() if k.startswith("__Host-profile_pend_")][0]
    assert n1 != n2
    assert (await prov.grants.consume_pending(f"txn:t1:{n1}")).sections == ["01-about-me"]


async def test_consent_has_dark_theme_and_keeps_the_boxes(stack):
    """Serve the consent screen in a dark color scheme, keeping the boxes and using no script."""
    prov, app = stack
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r, _ = await open_consent(c)
            assert "color-scheme:dark" in r.text and "#0f1115" in r.text
            assert r.text.index("color-scheme:dark") < r.text.index("</head>")
            assert 'name="sec"' in r.text and "<script" not in r.text.lower()


async def test_declared_name_loses_control_and_direction_characters(stack):
    """U+202E would reverse the text on screen; it is stripped before display and before storage."""
    prov, app = stack
    await new_txn(prov, client_id="Good\u202eApp\u0007")
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            before = await c.get("/consent", params={"txn_id": "t1"})  # sign-in page, no session yet
            after, _ = await open_consent(c)
    for page in (before, after):
        assert "\u202e" not in page.text and "\u0007" not in page.text and "GoodApp" in page.text
    g = await prov.grants.grant("Good\u202eApp", CB, "Good\u202eApp\u0007", ["01-about-me"])
    assert g.name == "GoodApp"


async def test_owner_screen_does_show_the_sections_and_descriptions(stack):
    """The positive side of the hidden-before-login tests: the owner really gets all of it."""
    prov, app = stack
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r, _ = await open_consent(c)
    assert all(x in r.text for x in ("01-about-me", "02-accounts", "03-education", "SECRET-DESCRIPTION-ABOUT"))


async def test_consent_screens_are_never_cached(stack):
    """Send no-store and a cookie-based Vary header with each consent screen."""
    prov, app = stack
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            before = await c.get("/consent", params={"txn_id": "t1"})
            after, _ = await open_consent(c)
    for r in (before, after):
        assert r.headers["cache-control"] == "no-store" and "cookie" in r.headers["vary"].lower()


async def test_panel_link_with_a_session_goes_straight_to_consent_and_plain_panel_is_unchanged(stack):
    """Redirect a panel link with a session straight to consent and leave the plain panel unchanged."""
    prov, app = stack
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            await open_consent(c)
            r = await c.get("/panel", params={"consent": "t1"}, headers=SAME_ORIGIN)
            assert r.status_code == 302 and r.headers["location"] == "https://example.com/consent?txn_id=t1"
            assert (await c.get("/panel")).status_code == 200  # no `consent`: the panel page itself


async def test_without_a_panel_the_screen_cannot_be_opened_and_shows_nothing(dirs):
    """Answer 503 and show no section when the server has no panel."""
    profile, proposals = dirs
    store = ProfileStore(profile, proposals)
    prov = make_provider(ENV, store.list_sections, storage=MemoryStore(), descriptions=DESCRIPTIONS)
    app = build_server(store, prov, "42", grants=prov.grants).http_app(path="/mcp")
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r = await c.get("/consent", params={"txn_id": "t1"})
    assert r.status_code == 503 and not [leak for leak in SECTION_LEAKS if leak in r.text]


async def test_a_name_made_only_of_invisible_characters_falls_back_to_the_client_id(stack):
    """Fall back to the client id when the declared name has only invisible characters."""
    prov, app = stack
    await new_txn(prov, client_id="\u200b\u202e")
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r = await c.get("/consent", params={"txn_id": "t1"})
    assert "App declared: <strong></strong>" not in r.text and "App declared: <strong>app</strong>" in r.text


async def test_long_or_odd_declared_names_cannot_rewrite_the_framework_page(stack):
    """A name that copies a stretch of the page template, with a line break, must not alter anything else."""
    prov, app = stack
    odd = 'a & b "quoted" <i>' + "x" * 90 + "\n" + "button-group"
    await new_txn(prov, client_id=odd)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r, _ = await open_consent(c)
    assert r.text.count('class="button-group"') == 1 and 'name="sec"' in r.text and "&lt;i&gt;" in r.text


async def test_the_panel_must_allow_the_same_account_as_the_server(dirs):
    """Refuse a panel configured for a different account than the server's."""
    profile, proposals = dirs
    store = ProfileStore(profile, proposals)
    prov = make_provider(ENV, store.list_sections, storage=MemoryStore())

    async def exchange(*_):
        """Fake a code exchange that returns account 7."""
        return "7"

    other = Panel(
        PanelConfig(
            base_url="https://example.com",
            secret_key=ENV["PROFILE_JWT_SIGNING_KEY"],
            client_id="c",
            client_secret="s",
            allowed_id="7",
            grants=prov.grants,
            valid_sections=store.list_sections,
            revoke=prov.revoke_app,
            exchange=exchange,
        )
    )
    with pytest.raises(ValueError, match="same GitHub account"):
        build_server(store, prov, "42", grants=prov.grants, panel=other)


@pytest.mark.parametrize("fetch_site", [None, "cross-site", "same-site", "none"])
async def test_a_login_link_from_another_site_stores_no_state_and_swaps_no_transaction(stack, fetch_site):
    """Refuse a login link from another site, leaving the owner's own sign-in untouched.

    The attacker's link /panel?consent=<their txn> must not start anything: no cookie, no redirect to GitHub,
    and the owner's own pending sign-in (state cookie) is left as it was.
    """
    prov, app = stack
    await new_txn(prov)
    await new_txn(prov, client_id="attacker", txn_id="evil1")
    headers = {} if fetch_site is None else {"Sec-Fetch-Site": fetch_site}
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r = await c.get("/panel", params={"consent": "evil1"}, headers=headers)
            assert r.status_code == 403 and not r.cookies and "location" not in r.headers
            assert "github.com" not in r.text and "attacker" not in r.text
            # the owner's real sign-in (same-origin click) is unaffected and is not hijacked afterwards
            back = await owner_login(c, "t1")
            assert back.headers["location"] == "https://example.com/consent?txn_id=t1"
            # even with a live session the foreign link does not move the browser to the attacker's screen
            r = await c.get("/panel", params={"consent": "evil1"}, headers=headers)
            assert r.status_code == 403 and "location" not in r.headers


async def test_plain_panel_login_still_works_from_anywhere(stack):
    """Allow the plain panel login from any origin, such as a typed address or a bookmark."""
    _, app = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            r = await c.get("/panel", headers={"Sec-Fetch-Site": "none"})  # typed address / bookmark
    assert r.status_code == 302 and r.headers["location"].startswith("https://github.com/login/oauth/authorize")


async def test_consent_screens_carry_exactly_one_referrer_policy(stack):
    """Send exactly one Referrer-Policy header on the consent screens and the panel: same-origin.

    Not ``no-referrer``: under it a browser puts ``Origin: null`` on the form POST (tests/test_browser_origin.py).
    ``same-origin`` still sends no URL to any other site.
    """
    prov, app = stack
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            before = await c.get("/consent", params={"txn_id": "t1"})
            after, _ = await open_consent(c)
            panel = await c.get("/panel")
    for r in (before, after, panel):
        assert r.headers.get_list("referrer-policy") == ["same-origin"], r.url


def test_the_nginx_example_does_not_duplicate_security_headers():
    """Check that the nginx example adds no second Referrer-Policy header."""
    from pathlib import Path

    conf = (Path(__file__).parent.parent / "deploy" / "nginx-profile-mcp.conf").read_text(encoding="utf-8")
    active = [line for line in conf.splitlines() if not line.lstrip().startswith("#")]
    assert not [line for line in active if "add_header" in line and "referrer-policy" in line.lower()]


async def test_consent_screens_cannot_be_framed(stack):
    """Forbid framing of the screen both before and after the owner signs in (clickjacking, MCP security practices)."""
    prov, app = stack
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            before = await c.get("/consent", params={"txn_id": "t1"})
            after, _ = await open_consent(c)
    for r in (before, after):
        assert r.status_code == 200
        assert r.headers.get("x-frame-options", "").upper() == "DENY"
        # a browser that knows ``frame-ancestors`` ignores the older header, so a loose one would undo it
        csp = r.headers.get("content-security-policy", "")
        assert "frame-ancestors" not in csp or "frame-ancestors 'none'" in csp


async def test_a_token_this_server_did_not_issue_is_refused(stack):
    """Refuse bearer tokens issued by someone else: a JWT signed with another key and a bare GitHub-style token."""
    import base64
    import hashlib
    import hmac
    import json

    def b64(data: bytes) -> str:
        """Return URL-safe base64 without padding, as JWTs use."""
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    head = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = b64(json.dumps({"sub": "42", "iss": "https://example.com", "exp": int(time.time()) + 600}).encode())
    sig = b64(hmac.new(b"another-key-" + b"z" * 32, f"{head}.{body}".encode(), hashlib.sha256).digest())
    foreign = [f"{head}.{body}.{sig}", "gho_" + "a" * 36]
    _, app = stack
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            codes = [
                (await c.post("/mcp", headers={"Authorization": f"Bearer {t}"}, json={})).status_code for t in foreign
            ]
    assert codes == [401, 401]
