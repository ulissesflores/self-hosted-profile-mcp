# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Tests for build_server: no login means no tools, default-deny without a grant, proposals can be switched off."""

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from profile_mcp.core import ProfileStore
from profile_mcp.server import build_server


def test_server_without_auth_only_starts_in_test_mode(dirs):
    """Refuse to build a server without auth outside test mode."""
    profile, proposals = dirs
    with pytest.raises(ValueError):
        build_server(ProfileStore(profile, proposals), auth=None)


async def test_client_without_token_sees_and_calls_nothing(dirs):
    """Expose no tools to a client that is not signed in."""
    profile, proposals = dirs
    srv = build_server(ProfileStore(profile, proposals), auth=None, owner_id="1", _insecure_test_mode=True)
    async with Client(srv) as c:
        assert await c.list_tools() == []
        with pytest.raises(ToolError, match="not authorized"):
            await c.call_tool("read_profile", {})
        with pytest.raises(ToolError, match="not authorized"):
            await c.call_tool("propose_fact", {"section": "01-about-me", "fact": "x", "source": "y"})


async def test_test_mode_with_check_released_exposes_tools(dirs):
    """List the four tools once the check passes, yet serve nothing without a grant."""
    profile, proposals = dirs
    srv = build_server(
        ProfileStore(profile, proposals),
        auth=None,
        owner_id="1",
        _insecure_test_mode=True,
        _check_override=lambda ctx: True,
    )
    async with Client(srv) as c:
        names = {t.name for t in await c.list_tools()}
        assert names == {"list_sections", "read_section", "read_profile", "propose_fact"}
        # no token means no grant: no section at all (default deny)
        r = await c.call_tool("list_sections", {})
        assert r.data == []
        with pytest.raises(ToolError, match="unknown section; use list_sections"):
            await c.call_tool("read_section", {"name": "01-about-me"})
        with pytest.raises(ToolError, match="unknown section; use list_sections"):
            await c.call_tool("read_section", {"name": "../secrets.sops"})
        with pytest.raises(
            ToolError, match="unknown section; use list_sections"
        ):  # without a grant on the section, proposing on it gets the masked error
            await c.call_tool("propose_fact", {"section": "01-about-me", "fact": "new fact", "source": "test"})
        with pytest.raises(
            ToolError, match="unknown section; use list_sections"
        ):  # read_profile with no granted section fails the same way
            await c.call_tool("read_profile", {})
    assert list(proposals.glob("*.md")) == []


async def test_unknown_section_error_text_is_the_masked_one(dirs):
    """Use the masked error text for a section the caller cannot read."""
    profile, proposals = dirs
    srv = build_server(
        ProfileStore(profile, proposals),
        auth=None,
        owner_id="1",
        _insecure_test_mode=True,
        _check_override=lambda ctx: True,
    )
    async with Client(srv) as c:
        with pytest.raises(ToolError, match="unknown section; use list_sections"):
            await c.call_tool("read_section", {"name": "01-about-me"})


async def test_proposals_off_do_not_register_the_tool(dirs):
    """Leave propose_fact unregistered when proposals are disabled."""
    profile, proposals = dirs
    srv = build_server(
        ProfileStore(profile, proposals),
        auth=None,
        owner_id="1",
        _insecure_test_mode=True,
        _check_override=lambda ctx: True,
        proposals_enabled=False,
    )
    async with Client(srv) as c:
        names = {t.name for t in await c.list_tools()}
        assert names == {"list_sections", "read_section", "read_profile"}
        with pytest.raises(ToolError, match="not found"):
            await c.call_tool("propose_fact", {"section": "01-about-me", "fact": "x", "source": "y"})
    assert list(proposals.glob("*.md")) == []
