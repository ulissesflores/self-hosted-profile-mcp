# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Tests for owner_check: only the numeric GitHub id in the token's sub claim is accepted."""

from types import SimpleNamespace

import pytest

from profile_mcp.server import owner_check


def ctx(claims):
    """Build a minimal check context carrying the given token claims, or no token."""
    token = None if claims is None else SimpleNamespace(claims=claims)
    return SimpleNamespace(token=token, component=None)


def test_no_token_denies():
    """Deny a request that has no token."""
    assert owner_check("42")(ctx(None)) is False


def test_matching_id_passes():
    """Allow a token whose sub is the owner id."""
    assert owner_check("42")(ctx({"sub": "42"})) is True


def test_only_the_numeric_id_is_checked_the_login_is_ignored():
    """Compare the numeric id only and ignore the login claim."""
    chk = owner_check("42")
    assert chk(ctx({"login": "someone-else", "sub": "42"})) is True  # a renamed login still passes
    assert chk(ctx({"login": "the-owner-login", "sub": "43"})) is False  # a matching login never helps


@pytest.mark.parametrize(
    "claims",
    [
        {},
        {"sub": ""},
        {"sub": None},
        {"sub": "43"},
        {"sub": "420"},
        {"sub": ["42"]},
        {"login": "owner"},
        {"login": ["owner"]},
    ],
)
def test_other_id_or_odd_claim_denies(claims):
    """Deny other ids and malformed or missing sub claims."""
    assert owner_check("42")(ctx(claims)) is False


@pytest.mark.parametrize("bad", ["", "owner-login", "4x2", " 42", None, 42])
def test_owner_id_must_be_a_numeric_string(bad):
    """Reject an owner id that is not a numeric string."""
    with pytest.raises(ValueError):
        owner_check(bad)
