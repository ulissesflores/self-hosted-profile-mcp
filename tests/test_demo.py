# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""The offline demo (used for the README animation) runs end to end and shows the filter working."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_demo_runs_and_shows_the_filter():
    """Run the offline demo and check the filter hides sections from each app."""
    out = subprocess.run(
        [sys.executable, str(ROOT / "examples" / "demo.py")], capture_output=True, text=True, check=True, cwd=ROOT
    ).stdout
    assert "list_sections -> ['01-about-me', '05-preferences']" in out
    assert out.count("unknown section; use list_sections") == 4  # 2 apps x (denied + nonexistent)
    assert "2030-01-15 09:30:00 UTC  Notes app" in out and "2030-01-15 09:30:01 UTC  Coding agent" in out
    assert "read 01-about-me" in out and "# 01" not in out.split("Access log")[1]
