# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Property tests for the invariant "denied = nonexistent" on every tool surface.

For any grant (a random subset of the real sections plus arbitrary junk names) and any section name:

* ``list_sections`` returns exactly the granted sections that exist;
* ``read_section`` and ``propose_fact`` on a denied section fail with the same message as on a name that
  never existed, so a caller cannot tell "denied" from "missing";
* ``read_profile`` never contains the text of a denied section, and with an empty effective grant it
  fails with the same message as an unknown section;
* ``ProfileStore.list_sections`` never lists a file that does not match the closed ``NN-slug`` rule.

Run: ``uv run pytest tests/test_property_denial.py``.
"""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

import httpx2 as httpx
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.exceptions import ToolError
from fastmcp.server.auth.providers.jwt import StaticTokenVerifier
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st
from key_value.aio.stores.memory import MemoryStore

from profile_mcp.core import ProfileStore
from profile_mcp.grants import GrantStore
from profile_mcp.server import build_server

SECTIONS = ["01-about-me", "02-accounts", "03-education", "04-work"]
UNKNOWN = "99-never-existed"
SETTINGS = settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.too_slow])

_junk = st.one_of(
    st.sampled_from(["", "..", "../01-about-me", "PROFILE", "secrets.sops", "01-about-me.md", "01-ABOUT-ME", "01-"]),
    st.text(max_size=24),
)
_grants = st.lists(st.one_of(st.sampled_from(SECTIONS), _junk), max_size=8)
_names = st.one_of(st.sampled_from(SECTIONS), st.just(UNKNOWN), _junk)


def _marker(name: str) -> str:
    """Return the unique text that proves a section's content was returned."""
    return f"MARKER<{name}>"


def _profile(root: Path) -> tuple[Path, Path]:
    """Create a profile folder with the four example sections and return it with the proposals folder."""
    profile, proposals = root / "profile", root / "proposals"
    profile.mkdir()
    for name in SECTIONS:
        (profile / f"{name}.md").write_text(f"# {name}\n\n{_marker(name)}\n", encoding="utf-8")
    return profile, proposals


def _client(app, token: str) -> Client:
    """Return an MCP client that talks to ``app`` in memory with a bearer token."""

    def factory(**kw):
        """Build the HTTP client the transport asks for, wired to the in-memory app."""
        kw.pop("transport", None)
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), **kw)

    return Client(StreamableHttpTransport("http://t/mcp", auth=token, httpx_client_factory=factory))


async def _failure(coro) -> str:
    """Await ``coro`` and return the tool error message, or ``NO-ERROR`` when it succeeds."""
    try:
        await coro
    except ToolError as e:
        return str(e)
    return "NO-ERROR"


async def _drive(granted: list[str], names: list[str]) -> None:
    """Run every tool against a server whose token holds ``granted`` and check the invariants for ``names``."""
    with tempfile.TemporaryDirectory() as tmp:
        profile, proposals = _profile(Path(tmp))
        token = {"sub": "42", "scopes": [], "client_id": "p", "sections": granted, "app": "P", "app_key": "kp"}
        srv = build_server(
            ProfileStore(profile, proposals),
            StaticTokenVerifier({"tok": token}),
            "42",
            grants=GrantStore(MemoryStore()),
        )
        app = srv.http_app(path="/mcp")
        effective = [s for s in SECTIONS if s in granted]
        async with app.router.lifespan_context(app), _client(app, "tok") as c:
            assert (await c.call_tool("list_sections", {})).data == effective
            missing_read = await _failure(c.call_tool("read_section", {"name": UNKNOWN}))
            missing_propose = await _failure(
                c.call_tool("propose_fact", {"section": UNKNOWN, "fact": "f", "source": "s"})
            )
            assert missing_read != "NO-ERROR" and missing_propose != "NO-ERROR"
            for name in names:
                if name in effective:
                    continue
                assert await _failure(c.call_tool("read_section", {"name": name})) == missing_read
                msg = await _failure(c.call_tool("propose_fact", {"section": name, "fact": "f", "source": "s"}))
                assert msg == missing_propose
            if effective:
                body = (await c.call_tool("read_profile", {})).content[0].text
                for s in SECTIONS:
                    assert (_marker(s) in body) == (s in effective)
            else:
                assert await _failure(c.call_tool("read_profile", {})) == missing_read
        assert not list(proposals.glob("*.md")), "a denied proposal must not create a file"


@SETTINGS
# Found by this test: a granted name with no file used to answer "unknown section" on propose_fact only.
@example(granted=[""], names=[""])
@example(granted=["05-removed"], names=["05-removed"])
@given(granted=_grants, names=st.lists(_names, max_size=6))
def test_denied_is_indistinguishable_from_nonexistent(granted: list[str], names: list[str]) -> None:
    """Whatever the grant, denied names fail like missing ones, and only granted text is returned."""
    asyncio.run(_drive(granted, names))


@SETTINGS
@given(
    files=st.lists(
        st.text(
            alphabet=st.characters(blacklist_characters="/\x00", blacklist_categories=("Cs",)), min_size=1, max_size=20
        ),
        max_size=12,
    )
)
@example(files=["01-about-me", "01-About-me", "99-a-symlink", "97-a-directory"])  # found by an earlier run
def test_store_lists_only_closed_rule_names(files: list[str]) -> None:
    """List exactly the ``NN-slug.md`` regular files: never a directory, a symlink, a FIFO or another name."""
    import os
    import re
    import stat

    rule = re.compile(r"[0-9]{2}-[a-z0-9][a-z0-9-]*")
    with tempfile.TemporaryDirectory() as tmp:
        profile = Path(tmp) / "profile"
        profile.mkdir()
        (profile / "97-a-directory.md").mkdir()
        (profile / "98-target.txt").write_text("x", encoding="utf-8")
        os.symlink(profile / "98-target.txt", profile / "99-a-symlink.md")
        (profile / "95-upper-case.MD").write_text("x", encoding="utf-8")
        if hasattr(os, "mkfifo"):
            os.mkfifo(profile / "96-a-fifo.md")
        fixtures = {"95-upper-case", "96-a-fifo", "97-a-directory", "99-a-symlink"}
        for f in files:
            if f in fixtures:  # never open the FIFO, the directory or the symlink for writing
                continue
            try:
                (profile / f"{f}.md").write_text("x", encoding="utf-8")
            except OSError:
                continue
        # What the folder really holds, read with lstat (the file system may have merged names that differ in case).
        regular = {
            e.name[:-3]
            for e in os.scandir(profile)
            if e.name.endswith(".md") and stat.S_ISREG(os.lstat(e.path).st_mode) and rule.fullmatch(e.name[:-3])
        }
        listed = ProfileStore(profile, Path(tmp) / "proposals").list_sections()
        assert listed == sorted(regular)
        assert not fixtures & set(listed)
