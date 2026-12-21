# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Run the whole verification in one command: the test suite, then the integrity seal.

Inputs: a checkout with the dependencies installed (``uv sync --frozen``). Outputs: the test summary and, on
success, the line ``provenance verified: chain_hash <digest>``. A non-zero exit means a test failed or a sealed
file differs from ``output/provenance.json``.

Run: ``uv run python run_all.py``.
Author: Carlos Ulisses Flores (ORCID 0000-0002-6034-7765). Repository:
https://github.com/ulissesflores/self-hosted-profile-mcp
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    """Run pytest, then ``make_provenance.py --verify``, and return the first non-zero exit code."""
    steps = (
        [sys.executable, "-m", "pytest", "-q", "-p", "no:logging"],
        [sys.executable, str(ROOT / "make_provenance.py"), "--verify"],
    )
    for cmd in steps:
        code = subprocess.run(cmd, cwd=ROOT).returncode
        if code:
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
