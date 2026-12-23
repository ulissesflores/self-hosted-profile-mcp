# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""The committed figures are exactly what the figure script draws from the committed measurements."""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import make_figures  # noqa: E402


def test_committed_figures_are_what_the_data_draw_and_carry_their_numbers():
    """Redraw every figure, compare it with the committed file and check selected headline numbers in it.

    Check the paper SVGs for ``<rect width=``, for a title after ``</desc>`` and for the formatted maximum size.
    """
    drawn = make_figures.render_all()
    assert drawn and all(
        (ROOT / "assets" / "figures" / name).read_text(encoding="utf-8") == svg for name, svg in drawn.items()
    )
    numbers = {r["id"]: r["value"] for r in json.loads((ROOT / "data" / "paper_numbers.json").read_text())["numbers"]}
    surface = drawn["surface-en-light.svg"]
    assert f"{numbers['surface.with_gate.page_bytes_min']:,} bytes" in surface
    assert f"{numbers['surface.without_gate.names_visible']} of {numbers['surface.sections']}" in surface
    assert f"{numbers['threats.covered']} covered" in drawn["threats-en-light.svg"]
    # the paper variant is transparent, leaves the title to the caption and prints numbers as the edition does
    hi = numbers["surface.without_gate.page_bytes_max"]
    for lang in ("en", "pt-BR", "es", "it"):
        for name in ("surface", "threats"):
            svg = drawn[f"{name}-{lang}-paper.svg"]
            assert "<rect width=" not in svg
            assert make_figures.TEXT[lang][f"{name}_title"] not in svg.split("</desc>", 1)[1]
        assert f"{hi:,}".replace(",", make_figures.TEXT[lang]["thousands"]) in drawn[f"surface-{lang}-paper.svg"]
    # the claim map is prose: its counts must be the matrix's (an earlier matrix left them stale)
    words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}
    claim = " ".join(make_figures.__doc__.split("threats-<lang>-<theme>.svg", 1)[1].split("Source:", 1)[0].split())
    stated = {
        k: words[w]
        for w, k in [
            (re.split(" (?:is|are) covered", claim, maxsplit=1)[0].rsplit(" ", 1)[1], "covered"),
            (claim.split(" partly", 1)[0].rsplit(" ", 1)[1], "partial"),
            (claim.split(" are left to the framework", 1)[0].rsplit(" ", 1)[1], "inherited"),
            (claim.split(" belong to clients", 1)[0].rsplit(" ", 1)[1], "out_of_scope"),
        ]
    }
    threats = json.loads((ROOT / "data" / "threat-matrix.json").read_text())["threats"]
    assert stated == {k: sum(t["status"] == k for t in threats) for k in stated}
