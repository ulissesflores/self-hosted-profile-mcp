# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Pins the public route list a reverse proxy has to expose (see deploy/)."""

from pathlib import Path

from key_value.aio.stores.memory import MemoryStore

from profile_mcp.core import ProfileStore
from profile_mcp.panel import Panel, PanelConfig
from profile_mcp.server import build_server, make_provider

ENV = {
    "PROFILE_GITHUB_CLIENT_ID": "id",
    "PROFILE_GITHUB_CLIENT_SECRET": "secret",
    "PROFILE_BASE_URL": "https://example.com",
    "PROFILE_JWT_SIGNING_KEY": "k" * 40,
    "PROFILE_OWNER_GITHUB_ID": "42",
}

EXPECTED = {
    "/mcp",
    "/authorize",
    "/token",
    "/register",
    "/consent",
    "/auth/callback",
    "/.well-known/oauth-authorization-server",
    "/.well-known/oauth-protected-resource/mcp",
}

PANEL_ROUTES = {
    "/panel",
    "/auth/callback/panel",
    "/panel/sections",
    "/panel/revoke",
    "/panel/logout",
    "/panel/redirects/preview",
    "/panel/redirects/allow",
    "/panel/redirects/dismiss",
    "/panel/redirects/remove",
}


def test_real_fastmcp_routes():
    """Expose exactly the OAuth and MCP routes the reverse proxy must forward."""
    prov = make_provider(ENV, storage=MemoryStore())
    routes = {r.path for r in prov.get_routes(mcp_path="/mcp")} | {"/mcp"}
    assert routes == EXPECTED


def test_panel_routes_are_pinned(dirs):
    """The reverse proxy exposes exactly these panel routes."""
    profile, proposals = dirs
    store = ProfileStore(profile, proposals)
    prov = make_provider(ENV, store.list_sections, storage=MemoryStore())
    panel = Panel(
        PanelConfig(
            base_url="https://example.com",
            secret_key="k" * 40,
            client_id="c",
            client_secret="s",
            allowed_id="42",
            grants=prov.grants,
            valid_sections=store.list_sections,
            revoke=prov.revoke_app,
        )
    )
    srv = build_server(store, prov, "42", grants=prov.grants, panel=panel)
    routes = {r.path for r in srv.http_app(path="/mcp").routes}
    assert PANEL_ROUTES <= routes
    extras = routes - EXPECTED - PANEL_ROUTES
    assert extras <= {"/.well-known/oauth-protected-resource"}, extras


def test_no_panel_routes_without_a_panel(dirs):
    """Register no panel route when the server is built without a panel."""
    profile, proposals = dirs
    store = ProfileStore(profile, proposals)
    prov = make_provider(ENV, store.list_sections, storage=MemoryStore())
    srv = build_server(store, prov, "42", grants=prov.grants)
    routes = {r.path for r in srv.http_app(path="/mcp").routes}
    assert not (PANEL_ROUTES & routes)


# ---- the nginx example never writes one-time secrets (code, state, transaction id) to the access log ----
NGINX = Path(__file__).parent.parent / "deploy" / "nginx-profile-mcp.conf"
QUERY_VARS = ("$request ", '$request"', "$request_uri", "$args", "$query_string", "$is_args", "$arg_")


def _active_lines() -> list[str]:
    """Return the nginx example's lines with comments and blanks removed."""
    return [
        line.split("#", 1)[0].strip()
        for line in NGINX.read_text(encoding="utf-8").splitlines()
        if line.split("#", 1)[0].strip()
    ]


def _location_blocks() -> dict[str, list[str]]:
    """Group the active nginx lines by the location block they belong to."""
    blocks, name, depth = {}, None, 0
    for line in _active_lines():
        if depth == 0 and line.startswith("location "):
            name, blocks[line.removesuffix("{").strip()] = line, []
        if name is not None:
            blocks[next(reversed(blocks))].append(line)
            depth += line.count("{") - line.count("}")
            if depth == 0:
                name = None
    return blocks


def test_nginx_log_format_has_no_query_variable():
    """Keep every query-string variable out of the profile_noquery log format."""
    formats = [line for line in _active_lines() if line.startswith("log_format profile_noquery")]
    assert len(formats) == 1
    assert not [v for v in QUERY_VARS if v in formats[0] + " "]


def test_every_location_that_carries_a_secret_in_the_query_logs_without_it():
    """Turn logging off or use the query-free format on routes whose query holds one-time secrets."""
    blocks = _location_blocks()
    secret_routes = [k for k in blocks if any(w in k for w in ("authorize", "consent", "callback", "panel"))]
    assert len(secret_routes) == 2, secret_routes  # the OAuth routes and the panel routes
    for loc in secret_routes:
        logs = [line for line in blocks[loc] if line.startswith("access_log")]
        assert logs and all(line == "access_log off;" or " profile_noquery;" in line for line in logs), loc


def test_no_location_logs_with_a_format_that_has_the_query():
    """Allow only the query-free format in any active access_log line."""
    for loc, lines in _location_blocks().items():
        for line in lines:
            if line.startswith("access_log") and line != "access_log off;":
                assert line.rstrip(";").split()[-1] == "profile_noquery", (loc, line)
