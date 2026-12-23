# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""No tool takes a state handle, so the threat "state handle hijacking" has nothing to attach to here.

The MCP security page describes the attack as: the server mints a handle (a cart or workflow id), returns it in a
tool result, and takes it back as a tool argument. The threat matrix calls that threat out of scope for this
server. These tests check the argument names (a section name to read; a section, a fact and its source to propose) and
compare the replies to selected values taken from tool results.

Argument names and descriptions are only labels, so two more tests follow the values. Runs of
four or more word characters, dots or hyphens are taken from one answer of each tool, section names aside, and each is
sent in every argument of every tool; the text of the answer, with proposal names masked, must match the one a made-up
value gets. Shorter strings and values with spaces are not tried. The last test plants a pair of tools that exchange a handle, and the probe catches it.
"""

import asyncio
import json
import re
import tempfile
from pathlib import Path

import httpx2 as httpx
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.exceptions import ToolError
from fastmcp.server.auth.providers.jwt import StaticTokenVerifier

from profile_mcp.core import ProfileStore, ProposalRejected
from profile_mcp.server import build_server, owner_check

ARGUMENTS = {
    "read_section": {"name"},
    "propose_fact": {"section", "fact", "source"},
    "list_sections": set(),
    "read_profile": set(),
}


def _tools(root: Path):
    """Return the tools of a server built over an empty profile."""
    mcp = build_server(ProfileStore(root, root), None, "1", _insecure_test_mode=True, _check_override=lambda ctx: True)
    return asyncio.run(mcp.list_tools())


def test_every_tool_argument_is_known_and_none_is_a_handle():
    """List the arguments of the four tools; a new argument must be added here on purpose."""
    with tempfile.TemporaryDirectory() as d:
        tools = _tools(Path(d))
    found = {t.name: set(t.parameters.get("properties", {})) for t in tools}
    assert found == ARGUMENTS
    flat = {a for args in found.values() for a in args}
    assert not {a for a in flat if any(w in a.lower() for w in ("handle", "cursor", "token", "session", "id"))}


def test_no_tool_result_is_documented_as_returning_a_handle():
    """The descriptions of the tools do not mention a handle, cursor or session identifier."""
    with tempfile.TemporaryDirectory() as d:
        tools = _tools(Path(d))
    text = json.dumps([(t.name, t.description) for t in tools]).lower()
    assert not any(w in text for w in ("handle", "cursor", "session id", "token"))


SECTIONS = ["01-about-me", "02-accounts", "03-education"]
OWNER = {"client_id": "x", "scopes": [], "sub": "42", "sections": SECTIONS, "app": "Test", "app_key": "k1"}
SAMPLE = {"name": "01-about-me", "section": "01-about-me", "fact": "Likes tea", "source": "chat"}
PROPOSAL = re.compile(r"\d{4}-\d\d-\d\d-\d{6}-mcp-[0-9a-f]{6}(?:\.md)?")


def _server(dirs):
    """Return the server over the test profile, for an app that holds every section, with room for proposals."""
    return build_server(ProfileStore(*dirs, max_pending=10_000), StaticTokenVerifier({"tok": OWNER}), "42")


def _never_returned(value: str) -> str:
    """Return a made-up control: another suffix for a proposal name, a ``q`` added to anything else."""
    if PROPOSAL.fullmatch(value):
        stem, dot, ext = value.partition(".")
        return stem[:-6] + "".join("fedcba9876543210"[int(c, 16)] for c in stem[-6:]) + dot + ext
    return value + "q"


async def _values_taken_back(srv) -> set[tuple[str, str]]:
    """Return each ``(tool, argument)`` whose reply differs from the control after masking proposal names.

    Section names are left out: they name the app's own granted data, and the caller may know them beforehand.
    """
    app = srv.http_app(path="/mcp")

    def factory(**kw):
        """Build an in-process HTTP client, whatever transport the caller passes."""
        kw.pop("transport", None)
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), **kw)

    async with app.router.lifespan_context(app):
        async with Client(StreamableHttpTransport("http://t/mcp", auth="tok", httpx_client_factory=factory)) as c:

            async def call(tool: str, args: dict) -> str:
                """Return the text a call gives, whether it is a result or an error."""
                try:
                    return "ok " + "\n".join(getattr(b, "text", "") for b in (await c.call_tool(tool, args)).content)
                except ToolError as e:
                    return f"error {e}"

            tools = {t.name: list(t.input_schema.get("properties", {})) for t in await c.list_tools()}
            assert {t: set(args) for t, args in tools.items()} == ARGUMENTS  # what the test on names sees
            results = [await call(t, {a: SAMPLE.get(a, "x") for a in args}) for t, args in tools.items()]
            assert all(r.startswith("ok ") for r in results), results
            returned = {w for r in results for w in re.findall(r"[\w.-]{4,}", r)} - set(SECTIONS)
            assert any(PROPOSAL.fullmatch(v) for v in returned)  # the one identifier the server does mint is probed
            taken = set()
            for tool, args in tools.items():
                for arg in args:
                    base = {a: SAMPLE.get(a, "x") for a in args}
                    for value in sorted(returned):
                        made_up = _never_returned(value)
                        seen = await call(tool, {**base, arg: value})
                        control = await call(tool, {**base, arg: made_up})
                        # proposal names are generated: compare the answers without them
                        if PROPOSAL.sub("P", seen) != PROPOSAL.sub("P", control):
                            taken.add((tool, arg))
            return taken


async def test_no_tool_takes_back_a_value_another_tool_returned(dirs):
    """Send each value to every argument and compare the reply with its control, proposal names masked."""
    assert await _values_taken_back(_server(dirs)) == set()


async def test_the_probe_catches_a_handle_under_the_known_argument_names(dirs):
    """Plant a handle without a new argument or a telling description: the probe above sees it."""
    srv, store, drafts, check = _server(dirs), ProfileStore(*dirs, max_pending=10_000), {}, owner_check("42")

    @srv.tool(name="propose_fact", auth=check, description="Propose a new fact.")
    def minting(section: str, fact: str, source: str) -> str:
        """Queue the proposal in the store, and keep the fact under the proposal's name."""
        try:
            name = store.propose_fact(section, fact, source)
        except ProposalRejected as e:
            raise ToolError(str(e)) from None
        drafts[name] = fact
        return f"Proposal recorded ({name}); waiting for the owner's approval."

    @srv.tool(name="read_section", auth=check, description="Read one section.")
    def redeeming(name: str) -> str:
        """Read a section from the store, and also give back the fact kept under a proposal's name."""
        try:
            return drafts[name] if name in drafts else store.read_section(name)
        except KeyError:
            raise ToolError("unknown section; use list_sections") from None

    assert await _values_taken_back(srv) == {("read_section", "name")}
