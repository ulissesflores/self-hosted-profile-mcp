# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""The 8-line server shown in docs/how-mcp-works.md really lists one tool and adds 2 + 3."""

import importlib.util
from pathlib import Path

from fastmcp import Client

PATH = Path(__file__).parent.parent / "docs" / "mcp-in-8-lines" / "tiny_server.py"
DOC = Path(__file__).parent.parent / "docs" / "how-mcp-works.md"


def _load():
    """Import the tiny server module straight from its file."""
    spec = importlib.util.spec_from_file_location("tiny_server", PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


async def test_tiny_server_lists_and_adds():
    """List one tool, add, and return 5 for 2 + 3."""
    async with Client(_load().mcp) as c:
        assert [t.name for t in await c.list_tools()] == ["add"]
        assert (await c.call_tool("add", {"a": 2, "b": 3})).content[0].text == "5"


def test_the_eight_lines_in_the_doc_are_the_file():
    """The snippet quoted in the doc matches the real file, so the doc cannot drift from the tested code."""
    src = PATH.read_text(encoding="utf-8")
    start = src.index("from fastmcp import FastMCP")
    end = src.index("if __name__")
    core = src[start:end].strip()
    assert core in DOC.read_text(encoding="utf-8")
