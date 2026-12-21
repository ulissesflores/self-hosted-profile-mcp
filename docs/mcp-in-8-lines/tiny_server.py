# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""The smallest useful MCP server: one tool. Run it, or check it with `--check`."""

import sys

from fastmcp import FastMCP

mcp = FastMCP("example")


@mcp.tool
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


if __name__ == "__main__":
    if "--check" in sys.argv:
        import asyncio

        from fastmcp import Client

        async def check() -> None:
            """Connect in memory, list the tools and call ``add``, printing both results."""
            async with Client(mcp) as c:
                print([t.name for t in await c.list_tools()])
                print((await c.call_tool("add", {"a": 2, "b": 3})).content[0].text)

        asyncio.run(check())
    else:
        mcp.run(transport="http", port=8000)
