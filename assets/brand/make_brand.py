# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Generate the README banner and the finding cards (5 languages x light/dark) from the code itself.

Claim-map ("no picture without a claim"):
- card 1: sections ticked by default on the consent screen -> counted from `consent_block`.
- card 2: tools the server exposes -> counted from `build_server`.
- card 3: built-in return addresses -> `DEFAULT_REDIRECT_URIS`.
- card 4: tests in the suite -> `pytest --collect-only`.
Every number is read here, written to `facts.json`, and locked by tests/test_brand_numbers.py.

Run: uv run python assets/brand/make_brand.py
"""

from __future__ import annotations

import asyncio
import json
import re
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from profile_mcp.consent_ui import consent_block  # noqa: E402
from profile_mcp.core import ProfileStore  # noqa: E402
from profile_mcp.server import DEFAULT_REDIRECT_URIS, build_server  # noqa: E402

OUT = Path(__file__).parent
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
THEMES = {
    "dark": dict(
        bg="#0f1115", panel="#171a21", line="#343b47", ink="#e6e8ec", mute="#a3acb9", acc="#2dd4bf", on_acc="#06201c"
    ),
    "light": dict(
        bg="#ffffff", panel="#f3f5f8", line="#c6ccd6", ink="#1b1f27", mute="#4d5766", acc="#0f766e", on_acc="#ffffff"
    ),
}
TEXT = {
    "en": dict(
        rtl=False,
        tag="Your profile, served to your AI apps. Only the sections you tick.",
        chips="MCP  ·  OAuth login  ·  consent per app and section  ·  self-hosted",
        cards=[
            "sections ticked by default",
            "tools, each filtered by the app's grant",
            "built-in return addresses; the rest wait for you",
            "tests",
        ],
    ),
    "pt-BR": dict(
        rtl=False,
        tag="Seu perfil, servido aos seus apps de IA. Só as seções que você marcar.",
        chips="MCP  ·  login OAuth  ·  consentimento por app e seção  ·  hospedagem própria",
        cards=[
            "seções marcadas por padrão",
            "ferramentas, todas filtradas pela concessão do app",
            "endereços de retorno embutidos; o resto espera por você",
            "testes",
        ],
    ),
    "es": dict(
        rtl=False,
        tag="Tu perfil, servido a tus apps de IA. Solo las secciones que marques.",
        chips="MCP  ·  login OAuth  ·  consentimiento por app y sección  ·  autoalojado",
        cards=[
            "secciones marcadas por defecto",
            "herramientas, todas filtradas por el permiso de la app",
            "direcciones de retorno integradas; el resto espera tu aprobación",
            "pruebas",
        ],
    ),
    "it": dict(
        rtl=False,
        tag="Il tuo profilo, servito alle tue app di IA. Solo le sezioni che spunti.",
        chips="MCP  ·  login OAuth  ·  consenso per app e sezione  ·  self-hosted",
        cards=[
            "sezioni spuntate di default",
            "strumenti, tutti filtrati dal permesso dell'app",
            "indirizzi di ritorno integrati; il resto attende te",
            "test",
        ],
    ),
    "he": dict(
        rtl=True,
        tag="הפרופיל שלך, מוגש לאפליקציות ה-AI שלך. רק הסעיפים שסימנת.",
        chips="MCP  ·  התחברות OAuth  ·  הסכמה לפי אפליקציה וסעיף  ·  אירוח עצמי",
        cards=[
            "סעיפים מסומנים כברירת מחדל",
            "כלים, כולם מסוננים לפי ההרשאה של האפליקציה",
            "כתובות חזרה מובנות; השאר ממתינות לאישורך",
            "בדיקות",
        ],
    ),
}


def measure() -> dict:
    """Read every number the pictures show from the code."""
    with tempfile.TemporaryDirectory() as d:
        store = ProfileStore(Path(d), Path(d))
        mcp = build_server(store, None, "1", _insecure_test_mode=True, _check_override=lambda ctx: True)
        tools = len(asyncio.run(mcp.list_tools()))
    ticked = consent_block("app", "example.com", ["01-a", "02-b"], []).count(" checked")
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:warnings", "tests"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    tests = int(re.search(r"(\d+) tests? collected", out).group(1))
    return {
        "ticked_by_default": ticked,
        "tools": tools,
        "builtin_redirects": len(DEFAULT_REDIRECT_URIS),
        "tests": tests,
    }


def wrap(s: str, width: int) -> list[str]:
    """Split text into lines of at most ``width`` characters, breaking only between words."""
    lines, cur = [], ""
    for w in s.split():
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur]


def text(x, y, s, fill, size, weight=400, anchor="start", rtl=False, mono=False):
    """Return an SVG text element, with right-to-left direction when ``rtl`` is set."""
    d = ' direction="rtl" unicode-bidi="plaintext"' if rtl else ""
    if rtl and anchor == "end":  # in right-to-left text, SVG "start" is the right-hand end
        anchor = "start"
    fam = MONO if mono else FONT
    return (
        f'<text x="{x}" y="{y}" text-anchor="{anchor}"{d} font-family="{fam}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}">{escape(s)}</text>'
    )


def logo(x, y, c):
    """Draw a profile card: three section rows, two ticked and one left empty."""
    g = [f'<rect x="{x}" y="{y}" width="150" height="150" rx="26" fill="{c["acc"]}"/>']
    for i, ticked in enumerate((True, True, False)):
        ry = y + 26 + i * 38
        g.append(
            f'<rect x="{x + 24}" y="{ry}" width="26" height="26" rx="6" fill="none" stroke="{c["on_acc"]}" '
            f'stroke-width="3"/>'
        )
        if ticked:
            g.append(
                f'<path d="M{x + 29} {ry + 13}l6 6 11-12" fill="none" stroke="{c["on_acc"]}" stroke-width="3.5" '
                f'stroke-linecap="round" stroke-linejoin="round"/>'
            )
        g.append(
            f'<rect x="{x + 62}" y="{ry + 8}" width="{64 if ticked else 40}" height="10" rx="5" '
            f'fill="{c["on_acc"]}" opacity="{0.9 if ticked else 0.4}"/>'
        )
    return "".join(g)


def banner(lang: str, theme: str) -> str:
    """Return the README banner SVG for one language and theme."""
    c, T = THEMES[theme], TEXT[lang]
    w, h = 1280, 270
    body = [f'<rect width="{w}" height="{h}" rx="18" fill="{c["bg"]}"/>']
    if T["rtl"]:
        body.append(logo(w - 70 - 150, 60, c))
        ax, anchor = w - 70 - 150 - 36, "end"
    else:
        body.append(logo(70, 60, c))
        ax, anchor = 70 + 150 + 36, "start"
    body.append(text(ax, 118, "self-hosted-profile-mcp", c["ink"], 56, 700, anchor, mono=False))
    body.append(text(ax, 168, T["tag"], c["ink"], 23, 400, anchor, T["rtl"]))
    body.append(text(ax, 212, T["chips"], c["mute"], 17, 400, anchor, T["rtl"]))
    alt = f"self-hosted-profile-mcp: {T['tag']}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-label="{escape(alt)}"><title>{escape(alt)}</title>{"".join(body)}</svg>'
    )


def cards(lang: str, theme: str, facts: dict) -> str:
    """Return the SVG with the four finding cards for one language and theme."""
    c, T = THEMES[theme], TEXT[lang]
    nums = [facts["ticked_by_default"], facts["tools"], facts["builtin_redirects"], facts["tests"]]
    w, h, cw, gap = 1280, 200, 292, 20
    body = [f'<rect width="{w}" height="{h}" rx="18" fill="{c["bg"]}"/>']
    order = list(range(4))
    if T["rtl"]:
        order.reverse()
    for pos, i in enumerate(order):
        x = 30 + pos * (cw + gap)
        body.append(
            f'<rect x="{x}" y="24" width="{cw}" height="152" rx="14" fill="{c["panel"]}" '
            f'stroke="{c["line"]}" stroke-width="1.5"/>'
        )
        cx = x + cw - 24 if T["rtl"] else x + 24
        anchor = "end" if T["rtl"] else "start"
        body.append(text(cx, 92, str(nums[i]), c["acc"], 58, 700, anchor))
        for k, line in enumerate(wrap(T["cards"][i], 30)[:3]):
            body.append(text(cx, 122 + k * 20, line, c["ink"], 15, 400, anchor, T["rtl"]))
    alt = "; ".join(f"{n} {lbl}" for n, lbl in zip(nums, T["cards"], strict=True))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-label="{escape(alt)}"><title>{escape(alt)}</title>{"".join(body)}</svg>'
    )


def main() -> None:
    """Measure the facts, then write ``facts.json`` and every banner and card."""
    facts = measure()
    (OUT / "facts.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    for lang in TEXT:
        for theme in THEMES:
            (OUT / f"banner-{lang}-{theme}.svg").write_text(banner(lang, theme), encoding="utf-8")
            (OUT / f"cards-{lang}-{theme}.svg").write_text(cards(lang, theme, facts), encoding="utf-8")
    print("brand written:", facts)


if __name__ == "__main__":
    main()
