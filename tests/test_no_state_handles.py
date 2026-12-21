# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""No tool takes a state handle, so the threat "state handle hijacking" has nothing to attach to here.

The MCP security page describes the attack as: the server mints a handle (a cart or workflow id), returns it in a
tool result, and takes it back as a tool argument. These tests pin the premise the threat matrix relies on to
call that threat out of scope for this server: every argument of every tool is data the caller already has (a
section name, a section and a fact to propose), and the server keeps nothing between two calls to look a handle up.
"""

import asyncio
import json
import tempfile
from pathlib import Path

from profile_mcp.core import ProfileStore
from profile_mcp.server import build_server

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
