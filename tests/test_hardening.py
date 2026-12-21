# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Hardening of the server wiring: closed redirect list, required env, numeric owner id, proposals flag."""

import pytest
from key_value.aio.stores.memory import MemoryStore

from profile_mcp.server import DEFAULT_REDIRECT_URIS, make_provider, owner_check

ENV = {
    "PROFILE_GITHUB_CLIENT_ID": "id",
    "PROFILE_GITHUB_CLIENT_SECRET": "secret",
    "PROFILE_BASE_URL": "https://example.com",
    "PROFILE_JWT_SIGNING_KEY": "k" * 40,
    "PROFILE_OWNER_GITHUB_ID": "12345",
}


def test_redirects_closed_list_without_open_wildcard():
    """Allow only explicit https or loopback redirect URIs, never a wildcard."""
    assert "https://claude.ai/api/mcp/auth_callback" in DEFAULT_REDIRECT_URIS
    assert all(u.startswith(("https://", "http://localhost", "http://127.0.0.1")) for u in DEFAULT_REDIRECT_URIS)
    assert "*" not in DEFAULT_REDIRECT_URIS and not any(u.endswith("*") for u in DEFAULT_REDIRECT_URIS)


def test_provider_receives_the_redirect_list():
    """Pass the default redirect list to the OAuth provider unchanged."""
    p = make_provider(ENV, storage=MemoryStore())
    assert list(p._allowed_client_redirect_uris) == list(DEFAULT_REDIRECT_URIS)


@pytest.mark.parametrize("missing", ["PROFILE_OWNER_GITHUB_ID", "PROFILE_JWT_SIGNING_KEY"])
def test_provider_without_a_required_variable_does_not_start(missing):
    """Refuse to build the provider when a required variable is missing."""
    env = {k: v for k, v in ENV.items() if k != missing}
    with pytest.raises(KeyError):
        make_provider(env)


def test_provider_refuses_a_non_numeric_id():
    """Refuse an owner id that is not numeric."""
    with pytest.raises(ValueError):
        make_provider({**ENV, "PROFILE_OWNER_GITHUB_ID": "alexexample"})


def test_owner_check_requires_a_numeric_id():
    """Require owner_check to be given a numeric id."""
    # Only the numeric id is checked (the login is not), so the id-only validation is what there is to pin.
    with pytest.raises(TypeError):
        owner_check()
    with pytest.raises(ValueError):
        owner_check("abc")
    with pytest.raises(ValueError):
        owner_check("")


def test_main_reads_the_proposals_flag():
    """Read PROFILE_PROPOSALS: on by default, off for any casing of the word off."""
    from profile_mcp.server import proposals_enabled_from_env

    assert proposals_enabled_from_env({}) is True
    assert proposals_enabled_from_env({"PROFILE_PROPOSALS": "off"}) is False
    assert proposals_enabled_from_env({"PROFILE_PROPOSALS": "OFF"}) is False
    assert proposals_enabled_from_env({"PROFILE_PROPOSALS": "on"}) is True
