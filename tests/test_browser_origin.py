# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""The Origin a real browser puts on this server's own forms, and the refusal of every other one.

A browser sends ``Origin: null`` (not the page's origin, and not nothing) on a form POST from a page served with
``Referrer-Policy: no-referrer`` (Fetch standard, "append a request Origin header"). The tests used to post either
no Origin at all or a hand-written one, so they never saw a form refused by its own page's policy. Here the Origin is
derived from the headers of the page that holds the form.
"""

import re

import httpx2 as httpx
import pytest
from key_value.aio.stores.memory import MemoryStore
from test_consent import CB, DESCRIPTIONS, ENV, http, new_txn, open_consent
from test_panel import sign_in

from profile_mcp.core import ProfileStore
from profile_mcp.grants import app_key
from profile_mcp.panel import Panel, PanelConfig
from profile_mcp.server import build_server, make_provider

SITE = "https://example.com"
FORMS = [
    ("sections", {"sec": ["02-accounts"]}),
    ("revoke", {}),
    ("logout", {}),
    ("redirects/preview", {"uri": "https://new.example/cb"}),
    ("redirects/allow", {"uri": "https://new.example/cb"}),
    ("redirects/dismiss", {"id": "x"}),
    ("redirects/remove", {"uri": "https://new.example/cb"}),
]


def browser_origin(page: httpx.Response) -> str:
    """Return the Origin a browser sends on a same-origin form POST from this page.

    The standard sets it to ``null`` when the page's referrer policy is ``no-referrer`` and to the page's own origin
    otherwise (only the last recognised token of the header counts).
    """
    values = page.headers.get_list("referrer-policy")
    assert len(values) == 1, "one Referrer-Policy header per page"
    return "null" if values[0].split(",")[-1].strip().lower() == "no-referrer" else SITE


def build(dirs, allowed_hosts):
    """Build the server with the panel; ``allowed_hosts`` turns on the same Host/Origin guard ``main()`` turns on."""
    profile, proposals = dirs
    store = ProfileStore(profile, proposals)
    prov = make_provider(ENV, store.list_sections, storage=MemoryStore(), descriptions=DESCRIPTIONS)

    async def exchange(cid, secret, code, redirect):
        """Fake the GitHub code exchange: every code is the owner."""
        return "42"

    panel = Panel(
        PanelConfig(
            base_url=SITE,
            secret_key=ENV["PROFILE_JWT_SIGNING_KEY"],
            client_id="cid",
            client_secret="secret",
            allowed_id="42",
            grants=prov.grants,
            valid_sections=store.list_sections,
            revoke=prov.revoke_app,
            redirects=prov.redirects,
            apply=prov.sync_redirects,
            exchange=exchange,
            descriptions=DESCRIPTIONS,
        )
    )
    srv = build_server(store, prov, "42", grants=prov.grants, panel=panel)
    # run() resolves the guard to "auto" for the loopback bind main() uses; http_app() alone leaves it off
    guard = "auto" if allowed_hosts else False
    return prov, srv.http_app(path="/mcp", host_origin_protection=guard, allowed_hosts=allowed_hosts)


@pytest.fixture
def guarded(dirs):
    """Server with the host guard of production (``allowed_hosts`` set, as in ``main()``)."""
    return build(dirs, ["example.com"])


@pytest.fixture
def bare(dirs):
    """Server without the host guard, so that the panel's own Origin check is the one that answers."""
    return build(dirs, None)


async def test_the_consent_form_works_with_the_origin_the_browser_sends(guarded):
    """Approve from the consent screen with the Origin its own policy makes a browser send."""
    prov, app = guarded
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            page, csrf = await open_consent(c)
            r = await c.post(
                "/consent",
                data={"txn_id": "t1", "csrf_token": csrf, "action": "approve", "sec": ["01-about-me"]},
                headers={"Origin": browser_origin(page)},
            )
    assert r.status_code == 302, (browser_origin(page), r.text)


@pytest.mark.parametrize("origin", ["null", "https://evil.example", "http://example.com"])
@pytest.mark.parametrize("which", ["guarded", "bare"])
async def test_the_consent_form_refuses_any_other_origin(request, which, origin):
    """Refuse the consent POST from a null, foreign or downgraded origin, with a valid CSRF token, and set no pending cookie.

    The unguarded build is the control: it accepts the same request, so the refusal comes from the guard.
    """
    prov, app = request.getfixturevalue(which)
    await new_txn(prov)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await open_consent(c)
            r = await c.post(
                "/consent",
                data={"txn_id": "t1", "csrf_token": csrf, "action": "approve", "sec": ["01-about-me"]},
                headers={"Origin": origin},
            )
    pending = [k for k in r.cookies if k.startswith("__Host-profile_pend_")]
    if which == "guarded":
        assert r.status_code == 403 and not pending
    else:  # without the guard the same request goes through: the guard is what refuses it above
        assert r.status_code == 302 and len(pending) == 1


@pytest.mark.parametrize("route,data", FORMS)
@pytest.mark.parametrize("which", ["guarded", "bare"])
async def test_every_panel_form_works_with_the_origin_the_browser_sends(request, which, route, data):
    """Post each panel form with the Origin the panel page's own policy makes a browser send (both layers)."""
    prov, app = request.getfixturevalue(which)
    k = app_key("app1", CB)
    await prov.grants.grant("app1", CB, "App", ["01-about-me"])
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            page, csrf = await sign_in(c)
            r = await c.post(
                f"/panel/{route}", data={"csrf": csrf, "key": k, **data}, headers={"Origin": browser_origin(page)}
            )
    assert r.status_code == (200 if route == "redirects/preview" else 303), (which, route, r.status_code)
    if route == "logout":  # it redirects even when it refuses: only the cookie tells the two apart
        assert "__Host-profile_panel=" in r.headers.get("set-cookie", "")
    if route == "revoke":  # not only "not refused": the grant is really gone
        assert await prov.grants.get(k) is None


@pytest.mark.parametrize("which", ["guarded", "bare"])
async def test_the_page_that_the_preview_returns_also_posts_with_its_own_origin(request, which):
    """Release a return address from the preview page with the Origin that page's policy makes a browser send."""
    prov, app = request.getfixturevalue(which)
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            page, csrf = await sign_in(c)
            preview = await c.post(
                "/panel/redirects/preview",
                data={"csrf": csrf, "uri": "https://new.example/cb"},
                headers={"Origin": browser_origin(page)},
            )
            assert preview.status_code == 200, preview.text
            csrf2 = re.search(r'name="csrf" value="([0-9a-f]+)"', preview.text).group(1)
            r = await c.post(
                "/panel/redirects/allow",
                data={"csrf": csrf2, "uri": "https://new.example/cb"},
                headers={"Origin": browser_origin(preview)},
            )
    assert r.status_code == 303
    assert [a.uri for a in await prov.redirects.allowed()] == ["https://new.example/cb"]


@pytest.mark.parametrize("origin", ["null", "https://evil.example", "http://example.com"])
@pytest.mark.parametrize("route", ["sections", "revoke", "redirects/allow"])
@pytest.mark.parametrize("which", ["guarded", "bare"])
async def test_every_panel_form_refuses_any_other_origin(request, which, route, origin):
    """Refuse a panel POST from a null, foreign or downgraded origin (both layers), with a valid CSRF token."""
    prov, app = request.getfixturevalue(which)
    k = app_key("app1", CB)
    await prov.grants.grant("app1", CB, "App", ["01-about-me"])
    async with app.router.lifespan_context(app):
        async with http(app) as c:
            _, csrf = await sign_in(c)
            r = await c.post(
                f"/panel/{route}",
                data={"csrf": csrf, "key": k, "uri": "https://new.example/cb", "sec": ["02-accounts"]},
                headers={"Origin": origin},
            )
    assert r.status_code == 403
    assert (await prov.grants.get(k)).sections == ["01-about-me"] and await prov.redirects.allowed() == []
