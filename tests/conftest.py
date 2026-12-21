# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Shared fixtures: a throwaway profile directory with generic example sections."""

import pytest

SECTIONS = {
    "01-about-me.md": "# 01 - About me\n\n| Fact | Value |\n|---|---|\n| Name | Alex Example |\n",
    "02-accounts.md": "# 02 - Accounts\n",
    "03-education.md": "# 03 - Education\n\nSecret03\n",
    "PROFILE.md": "# PROFILE\n\n# 01 - About me\n\n# 02 - Accounts\n",
}


@pytest.fixture
def dirs(tmp_path):
    """Build a profile directory with example sections and an empty proposals folder, and return both paths."""
    profile = tmp_path / "profile"
    profile.mkdir()
    for name, text in SECTIONS.items():
        (profile / name).write_text(text, encoding="utf-8")
    (profile / "secrets.sops.yaml").write_text("encrypted", encoding="utf-8")
    (profile / "PASTE-INTO-CHAT.md").write_text("outside", encoding="utf-8")
    proposals = tmp_path / "proposals"
    proposals.mkdir()
    return profile, proposals
