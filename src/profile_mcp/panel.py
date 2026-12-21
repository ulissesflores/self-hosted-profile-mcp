# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Web panel at /panel: connected apps, what each one sees, last access, change sections, revoke.

Own GitHub login (same OAuth App, callback /auth/callback/panel), allowlist by numeric id.
Session = signed cookie (HMAC) with no server-side state, 20 min, HttpOnly/Secure/Lax, `__Host-` prefix.
Every POST needs a CSRF token (HMAC of the session nonce) and an Origin equal to the base URL, when sent.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from html import escape
from urllib.parse import urlencode, urlparse

import httpx2 as httpx
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse, Response

from .descriptions import description_line
from .grants import GrantStore, format_utc
from .redirects import MAX_ATTEMPTS, RedirectStore, validate_redirect
from .theme import PANEL_CSS

PANEL_PATH = "/panel"
CONSENT_PATH = "/consent"
_TXN = re.compile(r"[A-Za-z0-9_-]{1,64}")  # FastMCP's transaction ids are URL-safe tokens
SESSION_COOKIE = "__Host-profile_panel"
STATE_COOKIE = "__Host-profile_panel_state"
SESSION_SECONDS = 20 * 60
STATE_SECONDS = 10 * 60
CALLBACK_PATH = "/auth/callback/panel"
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; "
    "base-uri 'none'; frame-ancestors 'none'",
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    # same-origin, not no-referrer: no other site gets a URL, yet the browser's own form POST carries this site's
    # Origin (under no-referrer it carries "null", which the Origin check below refuses)
    "Referrer-Policy": "same-origin",
}


async def github_user_id(client_id: str, client_secret: str, code: str, redirect_uri: str) -> str | None:
    """Exchange the code for a token, read the numeric account id and drop the token. Any failure = None."""
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.post(
                "https://github.com/login/oauth/access_token",
                data={
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "code": code,
                    "redirect_uri": redirect_uri,
                },
                headers={"Accept": "application/json"},
            )
            tok = r.json().get("access_token")
            if not isinstance(tok, str):
                return None
            u = await c.get(
                "https://api.github.com/user",
                headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"},
            )
            uid = u.json().get("id")
            return str(uid) if isinstance(uid, int) else None
    except Exception:
        return None


@dataclass
class PanelConfig:
    """Everything the panel needs: the GitHub OAuth App, the allowed account, the stores and the callbacks."""

    base_url: str
    secret_key: str  # the JWT signing key; derived with its own salt
    client_id: str
    client_secret: str
    allowed_id: str
    grants: GrantStore
    valid_sections: Callable[[], list[str]]
    revoke: Callable[[str], Awaitable[int]]
    exchange: Callable[[str, str, str, str], Awaitable[str | None]] = github_user_id
    redirects: RedirectStore | None = None  # released return addresses and blocked attempts
    apply: Callable[[], Awaitable[None]] | None = None  # reloads the provider's live list
    descriptions: dict | None = None  # one line per section


def _resp(html: str, status: int = 200) -> HTMLResponse:
    """Wrap HTML in a response carrying the panel's security headers."""
    r = HTMLResponse(html, status_code=status)
    r.headers.update(HEADERS)
    return r


def _redir(url: str, status: int = 302) -> RedirectResponse:
    """Build a redirect carrying the panel's security headers."""
    r = RedirectResponse(url, status_code=status)
    r.headers.update(HEADERS)
    return r


class Panel:
    """The owner's web panel: GitHub sign-in, the list of connected apps and the return-address screens."""

    def __init__(self, cfg: PanelConfig):
        """Keep the config and derive the cookie signing key and the expected Origin from it."""
        self.cfg = cfg
        self._k = hashlib.sha256(b"profile-panel|" + cfg.secret_key.encode()).digest()
        self._origin = cfg.base_url.rstrip("/")

    # ---- signed cookies ----
    def _sig(self, msg: str) -> str:
        """Return the HMAC-SHA256 of a message under the panel key, as hex."""
        return hmac.new(self._k, msg.encode(), hashlib.sha256).hexdigest()

    def _sign(self, msg: str, domain: str) -> str:  # the domain separates state, session and csrf (same key)
        """Return ``msg`` with a signature bound to ``domain`` appended."""
        return f"{msg}.{self._sig(domain + '|' + msg)}"

    def _open(self, value: str | None, domain: str) -> str | None:
        """Return the message of a signed value if its signature matches ``domain``, else ``None``."""
        if not value or "." not in value:
            return None
        msg, _, sig = value.rpartition(".")
        return msg if hmac.compare_digest(sig, self._sig(domain + "|" + msg)) else None

    def _session(self, request: Request) -> str | None:
        """Return the nonce of a valid session, or None."""
        msg = self._open(request.cookies.get(SESSION_COOKIE), "session")
        if not msg:
            return None
        exp, _, nonce = msg.partition(":")
        try:
            ok = int(exp) > time.time()
        except ValueError:
            return None
        return nonce if ok and nonce else None

    def _csrf(self, nonce: str) -> str:
        """Return the CSRF token tied to a session nonce."""
        return self._sig("csrf|" + nonce)

    def _set(self, r: Response, name: str, value: str, seconds: int) -> None:
        """Set a cookie that is Secure, HttpOnly and SameSite=Lax, valid for ``seconds``."""
        r.set_cookie(name, value, max_age=seconds, path="/", secure=True, httponly=True, samesite="lax")

    def has_session(self, request: Request) -> bool:
        """Return whether the browser holds a valid owner session (the owner signed in at GitHub)."""
        return self._session(request) is not None

    @staticmethod
    def login_for_consent(txn_id: str) -> str:
        """Path that signs the owner in and then returns to the consent screen of this transaction."""
        return f"{PANEL_PATH}?{urlencode({'consent': txn_id})}"

    # ---- handlers ----
    async def home(self, request: Request) -> Response:
        """Serve /panel: start the GitHub sign-in, continue to the consent screen, or show the panel."""
        txn = request.query_params.get("consent", "")
        txn = txn if _TXN.fullmatch(txn) else ""
        # Only a click on this server's own sign-in page may carry a transaction: a link from another site
        # (the attacker's) would otherwise store the state cookie and send the owner back to the consent screen
        # of the attacker's app. Fail closed: the header absent counts as not same-origin.
        if txn and request.headers.get("sec-fetch-site") != "same-origin":
            return _resp(
                "<h1>Start from the app</h1><p>Open the connection again from the app and use the "
                "sign-in button on this server's page.</p>",
                403,
            )
        if self._session(request) is None:
            state = secrets.token_urlsafe(24)
            r = _redir(
                "https://github.com/login/oauth/authorize?"
                + urlencode(
                    {"client_id": self.cfg.client_id, "redirect_uri": self._origin + CALLBACK_PATH, "state": state}
                )
            )
            # the transaction id rides in the signed state cookie; the page it returns to is always built here
            # (our origin + /consent), and the id must match a closed pattern
            self._set(r, STATE_COOKIE, self._sign(f"{state}~{txn}" if txn else state, "state"), STATE_SECONDS)
            return r
        if txn:
            return _redir(f"{self._origin}{CONSENT_PATH}?{urlencode({'txn_id': txn})}")
        return await self._page(request)

    async def callback(self, request: Request) -> Response:
        """Finish the GitHub sign-in: check the state, accept only the allowed account and set the session."""
        opened = self._open(request.cookies.get(STATE_COOKIE), "state")
        state, _, txn = (opened or "").partition("~")
        received = request.query_params.get("state", "")
        code = request.query_params.get("code", "")
        if not state or not code or not hmac.compare_digest(state, received):
            return _resp(
                f"<h1>Invalid login</h1><p>Open {PANEL_PATH} again, or start the connection again "
                "from the app (one sign-in at a time).</p>",
                400,
            )
        uid = await self.cfg.exchange(self.cfg.client_id, self.cfg.client_secret, code, self._origin + CALLBACK_PATH)
        if uid is None or uid != self.cfg.allowed_id:
            r = _resp("<h1>Access denied</h1>", 403)
            r.delete_cookie(STATE_COOKIE, path="/", secure=True, httponly=True, samesite="lax")
            return r
        back = (
            f"{self._origin}{CONSENT_PATH}?{urlencode({'txn_id': txn})}"
            if _TXN.fullmatch(txn)
            else self._origin + PANEL_PATH
        )
        r = _redir(back)
        self._set(
            r,
            SESSION_COOKIE,
            self._sign(f"{int(time.time()) + SESSION_SECONDS}:{secrets.token_urlsafe(16)}", "session"),
            SESSION_SECONDS,
        )
        r.delete_cookie(STATE_COOKIE, path="/", secure=True, httponly=True, samesite="lax")
        return r

    async def _post_ok(self, request: Request) -> tuple[str | None, dict]:
        """Validate session, Origin and CSRF; return (nonce, form), or (None, {}) on refusal."""
        nonce = self._session(request)
        if nonce is None:
            return None, {}
        origin = request.headers.get("origin")
        if origin is not None and origin != self._origin:
            return None, {}
        form = await request.form()
        if not hmac.compare_digest(str(form.get("csrf", "")), self._csrf(nonce)):
            return None, {}
        return nonce, form

    async def sections(self, request: Request) -> Response:
        """Save the sections ticked for one app, ignoring names that are not valid sections."""
        nonce, form = await self._post_ok(request)
        if nonce is None:
            return _resp("<h1>Refused</h1>", 403)
        valid = set(self.cfg.valid_sections())
        chosen = [str(v) for v in form.getlist("sec") if str(v) in valid]
        if await self.cfg.grants.update_sections(str(form.get("key", "")), chosen) is None:
            return _resp("<h1>App not found</h1>", 404)
        return _redir(self._origin + PANEL_PATH, 303)

    async def revoke(self, request: Request) -> Response:
        """Revoke one app's access."""
        nonce, form = await self._post_ok(request)
        if nonce is None:
            return _resp("<h1>Refused</h1>", 403)
        await self.cfg.revoke(str(form.get("key", "")))
        return _redir(self._origin + PANEL_PATH, 303)

    async def logout(self, request: Request) -> Response:
        """End the session by deleting its cookie."""
        nonce, _ = await self._post_ok(request)
        r = _redir(self._origin + PANEL_PATH, 303)
        if nonce is not None:
            r.delete_cookie(SESSION_COOKIE, path="/", secure=True, httponly=True, samesite="lax")
        return r

    # ---- return addresses ----
    def _simple_page(self, title: str, body: str, status: int = 200) -> Response:
        """Render a small page with a title, an HTML body and a link back to the panel."""
        return _resp(
            '<!doctype html><html lang="en"><meta charset="utf-8"><title>Return address</title>'
            + PANEL_CSS
            + '<body style="font-family:system-ui;max-width:760px;margin:24px auto;padding:0 12px">'
            f"<h1>{escape(title)}</h1>{body}"
            f'<p><a href="{PANEL_PATH}">Back to the panel</a></p></body></html>',
            status,
        )

    async def redirect_preview(self, request: Request) -> Response:
        """Show the domain prominently and ask for confirmation; stores nothing."""
        nonce, form = await self._post_ok(request)
        if nonce is None or self.cfg.redirects is None:
            return _resp("<h1>Refused</h1>", 403)
        raw = str(form.get("uri", ""))
        if not raw and form.get("id"):
            t = await self.cfg.redirects.attempt(str(form.get("id")))
            raw = t.uri if t else ""
        try:
            uri = validate_redirect(raw)
        except ValueError as e:
            return self._simple_page("Address refused", f"<p>{escape(str(e))}</p>", 400)
        host = escape(urlparse(uri).hostname or "")
        csrf = self._csrf(nonce)
        query_warning = (
            "<p><strong>Warning:</strong> the address has parameters (?). If the site can redirect "
            "elsewhere, the login code may leak; only allow it if you trust the site.</p>"
            if "?" in uri
            else ""
        )
        return self._simple_page(
            "Allow this return address?",
            f'<p style="font-size:1.6em">Domain: <strong>{host}</strong></p>'
            f"<p>Full address: <code>{escape(uri)}</code></p>"
            "<p>Allowing only affects NEW connections and grants nothing by itself: the app still goes through "
            "the section screen and your GitHub login. It applies to ANY app that uses this address. "
            "Check that the domain really belongs to the app you want to connect; the name an app declares "
            "is not verified.</p>" + query_warning + f'<form method="POST" action="{PANEL_PATH}/redirects/allow">'
            f'<input type="hidden" name="csrf" value="{csrf}" />'
            f'<input type="hidden" name="uri" value="{escape(uri, quote=True)}" />'
            '<button type="submit">Allow</button></form>',
        )

    async def redirect_allow(self, request: Request) -> Response:
        """Release a return address and reload the live list; show the reason if it is refused."""
        nonce, form = await self._post_ok(request)
        if nonce is None or self.cfg.redirects is None:
            return _resp("<h1>Refused</h1>", 403)
        try:
            await self.cfg.redirects.allow(str(form.get("uri", "")))
        except ValueError as e:
            return self._simple_page("Address refused", f"<p>{escape(str(e))}</p>", 400)
        if self.cfg.apply is not None:
            await self.cfg.apply()
        return _redir(self._origin + PANEL_PATH, 303)

    async def redirect_dismiss(self, request: Request) -> Response:
        """Dismiss one blocked attempt, or all of them when ``all=1``."""
        nonce, form = await self._post_ok(request)
        if nonce is None or self.cfg.redirects is None:
            return _resp("<h1>Refused</h1>", 403)
        if str(form.get("all", "")) == "1":
            await self.cfg.redirects.dismiss_all()
        else:
            await self.cfg.redirects.dismiss(str(form.get("id", "")))
        return _redir(self._origin + PANEL_PATH, 303)

    async def redirect_remove(self, request: Request) -> Response:
        """Withdraw a released return address and reload the live list."""
        nonce, form = await self._post_ok(request)
        if nonce is None or self.cfg.redirects is None:
            return _resp("<h1>Refused</h1>", 403)
        await self.cfg.redirects.remove(str(form.get("uri", "")))
        if self.cfg.apply is not None:
            await self.cfg.apply()
        return _redir(self._origin + PANEL_PATH, 303)

    async def _redirects_block(self, csrf: str) -> str:
        """Return the HTML for blocked attempts and released addresses, or nothing without a redirect store."""
        if self.cfg.redirects is None:
            return ""

        def form(action: str, field: str, value: str, label: str) -> str:
            """Build a one-button POST form for a return-address action."""
            return (
                f'<form method="POST" action="{PANEL_PATH}/redirects/{action}" style="display:inline">'
                f'<input type="hidden" name="csrf" value="{csrf}" />'
                f'<input type="hidden" name="{field}" value="{escape(value, quote=True)}" />'
                f'<button type="submit">{label}</button></form> '
            )

        def cimd_doc(t) -> str:  # CIMD: the client_id is the URL hosting the app's document (verified)
            """Return a line naming the host of the app's client document, or nothing if the id is not an https URL."""
            h = urlparse(t.client_id).hostname if t.client_id.startswith("https://") else None
            return f"App document hosted at: <strong>{escape(h)}</strong><br />" if h else ""

        attempts = await self.cfg.redirects.attempts()
        full = (
            "<p><strong>List full:</strong> new attempts are being ignored (could be flooding). "
            "Dismiss the ones you do not recognize and try connecting again, or paste the address below.</p>"
            if len(attempts) >= MAX_ATTEMPTS
            else ""
        )
        dismiss_all = form("dismiss", "all", "1", "Dismiss all") if attempts else ""
        waiting = "".join(
            f'<section style="border:1px solid #888;padding:10px;margin:10px 0">'
            f'<p style="font-size:1.3em">Domain: <strong>{escape(t.host)}</strong></p>'
            f"<p>Address: <code>{escape(t.uri)}</code><br />"
            f"Name declared by the app (not verified): {escape(t.name or '(no name)')}<br />"
            f"{cimd_doc(t)}Last attempt: {escape(format_utc(t.when))}</p>"
            f"{form('preview', 'id', t.id, 'Review and allow')}{form('dismiss', 'id', t.id, 'Dismiss')}</section>"
            for t in attempts
        )
        allowed = "".join(
            f"<li><strong>{escape(x.host)}</strong> <code>{escape(x.uri)}</code> "
            f"(allowed {escape(format_utc(x.created))}) {form('remove', 'uri', x.uri, 'Remove')}</li>"
            for x in await self.cfg.redirects.allowed()
        )
        return (
            "<h2>Apps waiting for approval</h2>"
            "<p>Connection attempts with a return address the server does not know (kept for 7 days, "
            "no token and no content).</p>"
            + full
            + (waiting or "<p>No blocked attempts.</p>")
            + dismiss_all
            + f'<form method="POST" action="{PANEL_PATH}/redirects/preview">'
            f'<input type="hidden" name="csrf" value="{csrf}" />'
            '<label>Paste a return address: <input type="text" name="uri" size="60" maxlength="300" /></label> '
            '<button type="submit">Review</button></form>'
            "<h2>Addresses you allowed</h2>"
            + (
                f"<ul>{allowed}</ul><p>Removing does not disconnect apps already connected: use Revoke above.</p>"
                if allowed
                else "<p>None.</p>"
            )
        )

    async def _page(self, request: Request) -> Response:
        """Render the panel: connected apps with their sections, return addresses and the latest reads."""
        nonce = self._session(request)
        csrf = self._csrf(nonce or "")
        valid = self.cfg.valid_sections()
        blocks = []
        for g in await self.cfg.grants.list_all():
            boxes = "".join(
                f'<label style="display:block"><input type="checkbox" name="sec" value="{escape(s, quote=True)}"'
                f"{' checked' if s in g.sections else ''} /> {escape(s)}</label>"
                f"{description_line(self.cfg.descriptions or {}, s)}"
                for s in valid
            )
            blocks.append(
                f'<section style="border:1px solid #888;padding:12px;margin:12px 0">'
                f"<h2>{escape(g.name)}</h2>"
                f"<p>Return domain: <strong>{escape(g.host)}</strong> · "
                f"last access: {escape(format_utc(g.last_access))} · "
                f"granted: {escape(format_utc(g.created))}</p>"
                f'<form method="POST" action="{PANEL_PATH}/sections">'
                f'<input type="hidden" name="csrf" value="{csrf}" />'
                f'<input type="hidden" name="key" value="{escape(g.key, quote=True)}" />'
                f'{boxes}<button type="submit">Save sections</button></form>'
                f'<form method="POST" action="{PANEL_PATH}/revoke" style="margin-top:8px">'
                f'<input type="hidden" name="csrf" value="{csrf}" />'
                f'<input type="hidden" name="key" value="{escape(g.key, quote=True)}" />'
                f'<button type="submit">Revoke (cuts access now)</button></form></section>'
            )
        rows = "".join(
            f"<tr><td>{escape(format_utc(a.when))}</td><td>{escape(a.app)}</td><td>{escape(a.section)}</td></tr>"
            for a in await self.cfg.grants.accesses(limit=50)
        )
        html = (
            '<!doctype html><html lang="en"><meta charset="utf-8"><title>Profile apps</title>'
            + PANEL_CSS
            + '<body style="font-family:system-ui;max-width:760px;margin:24px auto;padding:0 12px">'
            "<h1>Apps connected to the profile</h1>"
            + ("".join(blocks) or "<p>No apps connected.</p>")
            + await self._redirects_block(csrf)
            + "<h2>Latest reads (no content)</h2>"
            + (
                f"<table><tr><th>When</th><th>App</th><th>Section</th></tr>{rows}</table>"
                if rows
                else "<p>No reads recorded.</p>"
            )
            + f'<form method="POST" action="{PANEL_PATH}/logout"><input type="hidden" name="csrf" value="{csrf}" />'
            '<button type="submit">Log out</button></form></body></html>'
        )
        return _resp(html)

    def register(self, mcp) -> None:
        """Attach the panel pages and actions to the server as custom routes."""
        mcp.custom_route(PANEL_PATH, methods=["GET"])(self.home)
        mcp.custom_route(CALLBACK_PATH, methods=["GET"])(self.callback)
        mcp.custom_route(f"{PANEL_PATH}/sections", methods=["POST"])(self.sections)
        mcp.custom_route(f"{PANEL_PATH}/revoke", methods=["POST"])(self.revoke)
        mcp.custom_route(f"{PANEL_PATH}/logout", methods=["POST"])(self.logout)
        mcp.custom_route(f"{PANEL_PATH}/redirects/preview", methods=["POST"])(self.redirect_preview)
        mcp.custom_route(f"{PANEL_PATH}/redirects/allow", methods=["POST"])(self.redirect_allow)
        mcp.custom_route(f"{PANEL_PATH}/redirects/dismiss", methods=["POST"])(self.redirect_dismiss)
        mcp.custom_route(f"{PANEL_PATH}/redirects/remove", methods=["POST"])(self.redirect_remove)
