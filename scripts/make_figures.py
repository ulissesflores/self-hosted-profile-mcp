# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Draw the two figures of the paper from the committed measurements, as plain SVG, light and dark.

Claim map ("no figure without a claim"; every number drawn is read from ``data/``, none is typed here):

- ``surface-<lang>-<theme>.svg`` -> claim: *before the owner signs in, the consent screen shows an anonymous
  visitor nothing about the profile, and its size does not depend on the profile; with the gate removed
  (declared ablation) the same visitor reads every section name and description token, and the page grows with
  the profile.* Source: ``data/surface.json`` (``with_gate``, ``without_gate``), ``data/paper_numbers.json``.
- ``threats-<lang>-<theme>.svg`` -> claim: *of the eleven threats the MCP security page names, two are covered
  by tests, three partly, two are left to the framework, four belong to clients or to deployments or features this
  project does not have.* Source:
  ``data/threat-matrix.json`` and ``data/threats.json``.

Inputs: the JSON files above. Outputs: ``assets/figures/*.svg`` (outside the integrity seal; the script is inside
it, and ``tests/test_figures.py`` regenerates the files and compares them byte for byte). Only English text exists
so far: the paper editions add their languages to :data:`TEXT`.

Run::

    uv run python scripts/make_figures.py

Status: post hoc figures of committed measurements.
Author: Carlos Ulisses Flores (ORCID 0000-0002-6034-7765). Repository:
https://github.com/ulissesflores/self-hosted-profile-mcp
"""

from __future__ import annotations

import json
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "figures"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
THEMES = {
    "dark": dict(bg="#0f1115", line="#343b47", ink="#e6e8ec", mute="#a3acb9", good="#2dd4bf", bad="#fb923c"),
    "light": dict(bg="#ffffff", line="#c6ccd6", ink="#1b1f27", mute="#4d5766", good="#0f766e", bad="#c2410c"),
}
STATUS_COLOR = {  # per theme: covered, partial, inherited, out of scope
    "dark": {"covered": "#2dd4bf", "partial": "#fbbf24", "inherited": "#60a5fa", "out_of_scope": "#8b95a5"},
    "light": {"covered": "#0f766e", "partial": "#b45309", "inherited": "#1d4ed8", "out_of_scope": "#5b6573"},
}
TEXT = {
    "en": {
        "surface_title": "Consent screen before sign-in: what an anonymous visitor can read",
        "surface_desc": (
            "Page size against the number of sections in the profile. With the owner gate the page is the same "
            "{with_bytes} bytes for every profile and shows no section name. With the gate removed it grows with the "
            "profile and shows every name and description token."
        ),
        "x_label": "sections in the profile",
        "y_label": "size of the page, bytes",
        "with_gate": "owner gate on (the project)",
        "without_gate": "owner gate removed (ablation)",
        "reads": "Names read: {a} of {n} (gate on), {b} of {n} (gate removed).  "
        "Description tokens read: {c} of {t}, {d} of {t}.",
        "profiles": "{k} random profiles, fixed seeds. Page checked without any cookie.",
        "threats_title": "The eleven threats of the MCP security page, against this project",
        "threats_sub": "{c} covered by tests, {p} partly, {i} left to the framework, {o} for clients or other setups. "
        "Revision {rev}, read {date}.",
        "status": {
            "covered": "covered",
            "partial": "partial",
            "inherited": "framework",
            "out_of_scope": "not this project",
        },
        "tests": "{n} tests",
    }
}


def _svg(w: int, h: int, c: dict, title: str, desc: str, body: list[str]) -> str:
    """Wrap ``body`` in an SVG document with an accessible title and description."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-labelledby="t d" font-family="{FONT}">\n<title id="t">{escape(title)}</title>\n'
        f'<desc id="d">{escape(desc)}</desc>\n<rect width="{w}" height="{h}" rx="14" fill="{c["bg"]}"/>\n'
        + "\n".join(body)
        + "\n</svg>\n"
    )


def _text(x: float, y: float, s: str, fill: str, size: int = 14, anchor: str = "start", weight: str = "400") -> str:
    """Return one ``<text>`` element."""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" text-anchor="{anchor}" '
        f'font-weight="{weight}">{escape(s)}</text>'
    )


def surface(lang: str, theme: str) -> str:
    """Return the figure of the consent screen size against profile size, with the gate and without it."""
    c, T = THEMES[theme], TEXT[lang]
    d = json.loads((ROOT / "data" / "surface.json").read_text(encoding="utf-8"))
    on, off = d["with_gate"], d["without_gate"]
    w, h, left, right, top, bottom = 800, 430, 90, 760, 80, 320
    xs = on["sections_per_seed"]
    x0, x1 = min(xs), max(xs)
    ymax = 20000
    px = lambda n: left + (n - x0) / (x1 - x0) * (right - left)  # noqa: E731
    py = lambda b: bottom - b / ymax * (bottom - top)  # noqa: E731
    body = [_text(30, 38, T["surface_title"], c["ink"], 18, weight="600")]
    for b in range(0, ymax + 1, 5000):
        body.append(f'<line x1="{left}" y1="{py(b):.1f}" x2="{right}" y2="{py(b):.1f}" stroke="{c["line"]}"/>')
        body.append(_text(left - 10, py(b) + 5, f"{b:,}", c["mute"], 12, "end"))
    for n in range(x0, x1 + 1):
        body.append(_text(px(n), bottom + 20, str(n), c["mute"], 12, "middle"))
    body.append(_text((left + right) / 2, bottom + 42, T["x_label"], c["mute"], 13, "middle"))
    body.append(
        _text(30, (top + bottom) / 2, T["y_label"], c["mute"], 13, "middle").replace(
            "<text", '<text transform="rotate(-90 30 %.1f)"' % ((top + bottom) / 2), 1
        )
    )
    for n, b in zip(xs, off["get_bytes"], strict=True):
        body.append(f'<rect x="{px(n) - 5:.1f}" y="{py(b) - 5:.1f}" width="10" height="10" fill="{c["bad"]}"/>')
    for n, b in zip(xs, on["get_bytes"], strict=True):
        body.append(f'<circle cx="{px(n):.1f}" cy="{py(b):.1f}" r="5" fill="{c["good"]}"/>')
    body.append(
        _text(left + 10, top - 22, T["with_gate"] + f": {on['get_bytes_min']:,} bytes", c["good"], 13, weight="600")
    )
    body.append(
        _text(
            left + 10,
            top - 6,
            T["without_gate"] + f": {off['get_bytes_min']:,} to {off['get_bytes_max']:,} bytes",
            c["bad"],
            13,
            weight="600",
        )
    )
    names, tokens = on["sections_total"], on["tokens_possible_total"]
    body.append(
        _text(
            30,
            392,
            T["reads"].format(
                a=on["names_visible_total"],
                b=off["names_visible_total"],
                n=names,
                c=on["tokens_visible_total"],
                d=off["tokens_visible_total"],
                t=tokens,
            ),
            c["ink"],
            13,
        )
    )
    body.append(_text(30, 412, T["profiles"].format(k=on["seeds"]), c["mute"], 12))
    desc = T["surface_desc"].format(with_bytes=on["get_bytes_min"])
    return _svg(w, h, c, T["surface_title"], desc, body)


def threats(lang: str, theme: str) -> str:
    """Return the figure that lists the eleven threats with their status and the tests cited."""
    c, T = THEMES[theme], TEXT[lang]
    matrix = json.loads((ROOT / "data" / "threat-matrix.json").read_text(encoding="utf-8"))
    n = json.loads((ROOT / "data" / "threats.json").read_text(encoding="utf-8"))
    rows = matrix["threats"]
    w, h = 800, 130 + 30 * len(rows)
    body = [
        _text(30, 38, T["threats_title"], c["ink"], 18, weight="600"),
        _text(
            30,
            62,
            T["threats_sub"].format(
                c=n["covered"],
                p=n["partial"],
                i=n["inherited"],
                o=n["out_of_scope"],
                rev=n["protocol_revision"],
                date=n["consulted"],
            ),
            c["mute"],
            13,
        ),
    ]
    for i, t in enumerate(rows):
        y = 100 + 30 * i
        col = STATUS_COLOR[theme][t["status"]]
        body.append(f'<line x1="30" y1="{y + 10}" x2="{w - 30}" y2="{y + 10}" stroke="{c["line"]}"/>')
        body.append(f'<circle cx="42" cy="{y - 5}" r="6" fill="{col}"/>')
        body.append(_text(60, y, t["title"], c["ink"], 14))
        body.append(_text(560, y, T["status"][t["status"]], col, 14, weight="600"))
        k = len(t["evidence"])
        if k:
            body.append(_text(w - 30, y, T["tests"].format(n=k), c["mute"], 13, "end"))
    return _svg(
        w,
        h,
        c,
        T["threats_title"],
        T["threats_sub"].format(
            c=n["covered"],
            p=n["partial"],
            i=n["inherited"],
            o=n["out_of_scope"],
            rev=n["protocol_revision"],
            date=n["consulted"],
        ),
        body,
    )


def render_all() -> dict[str, str]:
    """Return every figure as ``{file name: SVG text}``."""
    return {
        f"{name}-{lang}-{theme}.svg": fn(lang, theme)
        for lang in TEXT
        for theme in THEMES
        for name, fn in (("surface", surface), ("threats", threats))
    }


def main() -> int:
    """Write the figures to ``assets/figures/`` and return the process exit code."""
    OUT.mkdir(parents=True, exist_ok=True)
    for name, svg in render_all().items():
        (OUT / name).write_text(svg, encoding="utf-8")
        print(f"wrote assets/figures/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
