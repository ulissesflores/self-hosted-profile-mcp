# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Offline demo of the consent filter: two apps, two different grants, one profile.

Shows what each app can list and read, what a denied section looks like, and the content-free access log.
No network and no login: tokens are faked with the same claims a real grant produces.

Run: uv run python examples/demo.py
"""

import asyncio
import logging
import tempfile
from pathlib import Path

import httpx2 as httpx
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.exceptions import ToolError
from fastmcp.server.auth.providers.jwt import StaticTokenVerifier
from key_value.aio.stores.memory import MemoryStore

from profile_mcp.core import ProfileStore
from profile_mcp.grants import GrantStore, format_utc
from profile_mcp.server import build_server

PROFILE = Path(__file__).parent / "profile"
# The demo prints a fixed, fictional clock (2030-01-15 09:30:00 UTC, one second per read) instead of the real
# time, so a recording of it never shows when it was made.
FICTIONAL_START = 1894699800
OWNER = {"sub": "42", "scopes": []}
TOKENS = {
    "notes": {
        **OWNER,
        "client_id": "notes",
        "sections": ["01-about-me", "05-preferences"],
        "app": "Notes app",
        "app_key": "k1",
    },
    "coder": {
        **OWNER,
        "client_id": "coder",
        "sections": ["01-about-me", "03-work", "04-infrastructure"],
        "app": "Coding agent",
        "app_key": "k2",
    },
}


def client(app, token):
    """Build an MCP client that talks to the in-process app and sends ``token`` as its bearer token."""

    def factory(**kw):
        """Create an HTTP client wired straight to the app, with no network."""
        kw.pop("transport", None)
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), **kw)

    return Client(StreamableHttpTransport("http://demo/mcp", auth=token, httpx_client_factory=factory))


def say(line: str = "") -> None:
    """Print a line and flush, so the output appears in order."""
    print(line, flush=True)


async def main() -> None:
    """Run the demo: each app lists and reads its sections, then the access log is printed."""
    with tempfile.TemporaryDirectory() as proposals:
        grants = GrantStore(MemoryStore())
        server = build_server(ProfileStore(PROFILE, Path(proposals)), StaticTokenVerifier(TOKENS), "42", grants=grants)
        app = server.http_app(path="/mcp")
        async with app.router.lifespan_context(app):
            for token, label in (("notes", "Notes app"), ("coder", "Coding agent")):
                say(f"== {label}")
                async with client(app, token) as c:
                    names = (await c.call_tool("list_sections", {})).data
                    say(f"list_sections -> {names}")
                    text = (await c.call_tool("read_section", {"name": names[0]})).content[0].text
                    say(f"read_section({names[0]}) -> {text.splitlines()[0]!r} ...")
                    for denied in ("02-contacts", "99-nope"):
                        try:
                            await c.call_tool("read_section", {"name": denied})
                        except ToolError as e:
                            say(f"read_section({denied}) -> {e}")
                say()
            say("== Access log (names only, never content)")
            for i, a in enumerate(reversed(await grants.accesses())):
                say(f"{format_utc(FICTIONAL_START + i)}  {a.app:<13} read {a.section}")


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)  # keep the framework's error banners out of the demo output
    asyncio.run(main())
