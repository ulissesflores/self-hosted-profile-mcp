# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""The committed figures are exactly what the figure script draws from the committed measurements."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import make_figures  # noqa: E402


def test_committed_figures_are_what_the_data_draw_and_carry_their_numbers():
    """Redraw every figure and compare with the committed file; each headline number must be printed in it."""
    drawn = make_figures.render_all()
    assert drawn and all(
        (ROOT / "assets" / "figures" / name).read_text(encoding="utf-8") == svg for name, svg in drawn.items()
    )
    numbers = {r["id"]: r["value"] for r in json.loads((ROOT / "data" / "paper_numbers.json").read_text())["numbers"]}
    surface = drawn["surface-en-light.svg"]
    assert f"{numbers['surface.with_gate.page_bytes_min']:,} bytes" in surface
    assert f"{numbers['surface.without_gate.names_visible']} of {numbers['surface.sections']}" in surface
    assert f"{numbers['threats.covered']} covered" in drawn["threats-en-light.svg"]
