# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Generate the SVG diagrams used in the docs (light and dark) from code.

Purpose: keep every diagram reproducible and in sync with the text. Output: docs/assets/<name>-{light,dark}.svg.
Run: python docs/assets/make_diagrams.py
"""

from __future__ import annotations

from html import escape
from pathlib import Path

OUT = Path(__file__).parent
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
THEMES = {
    "dark": dict(
        bg="#0f1115", panel="#171a21", line="#343b47", ink="#e6e8ec", mute="#a3acb9", acc="#2dd4bf", warn="#fbbf24"
    ),
    "light": dict(
        bg="#ffffff", panel="#f3f5f8", line="#c6ccd6", ink="#1b1f27", mute="#4d5766", acc="#0f766e", warn="#92400e"
    ),
}


def t(x, y, s, c, size=14, anchor="middle", weight=400, mono=False):
    """Return an SVG text element with escaped content."""
    fam = MONO if mono else FONT
    return (
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{fam}" font-size="{size}" '
        f'font-weight="{weight}" fill="{c}">{escape(s)}</text>'
    )


def box(x, y, w, h, c, stroke=None, fill=None, r=10, sw=1.5):
    """Return a rounded rectangle in the theme's panel colors, with optional stroke and fill overrides."""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill or c["panel"]}" '
        f'stroke="{stroke or c["line"]}" stroke-width="{sw}"/>'
    )


def svg(w, h, body, c, title, desc):
    """Wrap diagram elements in an accessible SVG with a title, a description and an arrowhead marker."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-labelledby="t d"><title id="t">{escape(title)}</title><desc id="d">{escape(desc)}</desc>'
        f'<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
        f'orient="auto"><path d="M0 0L10 5L0 10z" fill="{c["acc"]}"/></marker></defs>'
        f'<rect width="{w}" height="{h}" rx="14" fill="{c["bg"]}"/>{body}</svg>'
    )


def arrow(x1, y1, x2, y2, c, dashed=False):
    """Return a straight arrow between two points, dashed for a reply."""
    d = ' stroke-dasharray="6 5"' if dashed else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c["acc"]}" stroke-width="2"{d} marker-end="url(#ar)"/>'
    )


def login_flow(c):
    """Return the sequence diagram of the eight login steps between you, the AI app, this server and GitHub."""
    cols = {"You": 110, "AI app": 340, "This server": 600, "GitHub": 830}
    top, step, n = 64, 52, 8
    h = top + step * n + 6
    b = []
    for name, x in cols.items():
        b.append(box(x - 70, 14, 140, 34, c, stroke=c["acc"] if name == "This server" else None))
        b.append(t(x, 36, name, c["ink"], 15, weight=600))
        b.append(
            f'<line x1="{x}" y1="50" x2="{x}" y2="{h - 12}" stroke="{c["line"]}" stroke-width="1.5" '
            f'stroke-dasharray="3 5"/>'
        )
    msgs = [
        ("You", "AI app", "1  paste the server address", False),
        ("AI app", "This server", "2  call without a token -> 401 + where login is described", False),
        ("AI app", "This server", "3  introduce itself + return address (checked against the list)", False),
        ("You", "GitHub", "4  owner signs in at GitHub (sections stay hidden until now)", False),
        ("This server", "You", "5  consent screen: tick sections (all unticked)", True),
        ("GitHub", "This server", "6  app login -> code", False),
        ("This server", "AI app", "7  owner id checked; code -> token; grant bound", True),
        ("AI app", "This server", "8  every call: token -> grant -> only ticked sections", False),
    ]
    for i, (a, z, label, back) in enumerate(msgs):
        y = top + step * i + 22
        x1, x2 = cols[a], cols[z]
        s = 1 if x2 > x1 else -1
        b.append(arrow(x1 + 4 * s, y, x2 - 6 * s, y, c, dashed=back))
        lx = (x1 + x2) / 2
        b.append(t(lx, y - 9, label, c["ink"], 13))
    return svg(
        940,
        h,
        "".join(b),
        c,
        "Login walk-through",
        "Sequence of eight steps between you, the AI app, this server and GitHub, from pasting the address "
        "to filtered reads.",
    )


def architecture(c):
    """Return the diagram of the AI apps, this server, GitHub, the profile folder and the local MCP."""
    b = []
    b.append(box(20, 60, 170, 190, c))
    b.append(t(105, 86, "AI apps", c["ink"], 15, weight=600))
    for i, s in enumerate(["claude.ai", "ChatGPT", "Claude Code"]):
        b.append(box(36, 104 + i * 44, 138, 34, c, fill=c["bg"]))
        b.append(t(105, 126 + i * 44, s, c["ink"], 13))
    b.append(box(290, 20, 330, 270, c, stroke=c["acc"], sw=2))
    b.append(t(455, 46, "This server (your domain, HTTPS)", c["ink"], 15, weight=600))
    parts = [
        ("OAuth + consent", "per app, per section"),
        ("Grant filter", "every call, default deny"),
        ("Panel", "revoke, sections, return addresses"),
        ("Access log", "who read what, no content"),
    ]
    for i, (a, bb) in enumerate(parts):
        y = 64 + i * 56
        b.append(box(306, y, 298, 46, c, fill=c["bg"]))
        b.append(t(455, y + 20, a, c["ink"], 14, weight=600))
        b.append(t(455, y + 37, bb, c["mute"], 12))
    b.append(box(730, 20, 180, 80, c))
    b.append(t(820, 52, "GitHub", c["ink"], 15, weight=600))
    b.append(t(820, 74, "confirms who signed in", c["mute"], 12))
    b.append(box(730, 130, 180, 90, c))
    b.append(t(820, 160, "Profile folder", c["ink"], 15, weight=600))
    b.append(t(820, 182, "01-about-me.md ...", c["mute"], 12, mono=True))
    b.append(t(820, 202, "read-only, closed list", c["mute"], 12))
    b.append(arrow(190, 156, 286, 156, c))
    b.append(arrow(624, 60, 726, 60, c))
    b.append(arrow(624, 176, 726, 176, c))
    b.append(box(290, 330, 330, 70, c, stroke=c["warn"]))
    b.append(t(455, 358, "Local MCP (stdio, your machine only)", c["ink"], 14, weight=600))
    b.append(t(455, 380, "sensitive file; never on the server", c["mute"], 12))
    b.append(box(20, 330, 170, 70, c))
    b.append(t(105, 358, "Local apps", c["ink"], 14, weight=600))
    b.append(t(105, 380, "same machine only", c["mute"], 12))
    b.append(arrow(190, 365, 286, 365, c))
    return svg(
        930,
        420,
        "".join(b),
        c,
        "Architecture",
        "AI apps call this server over HTTPS; the server uses GitHub for login and a read-only folder for the "
        "profile; sensitive data stays in a local MCP for local apps only.",
    )


def layers(c):
    """Return the four-card diagram of protocol, client, server and API."""
    b = []
    cards = [
        ("Protocol", "the agreement", "messages, JSON, order", c["acc"]),
        ("Client", "the AI app", "claude.ai, ChatGPT, Claude Code", c["ink"]),
        ("Server", "your program", "keeps the profile, filters reads", c["ink"]),
        ("API", "a service's door", "MCP is a standard way to call it", c["ink"]),
    ]
    for i, (a, bb, d, col) in enumerate(cards):
        x = 20 + i * 232
        b.append(box(x, 40, 212, 130, c, stroke=c["acc"] if i == 0 else None))
        b.append(t(x + 106, 78, a, col, 20, weight=700))
        b.append(t(x + 106, 104, bb, c["mute"], 13))
        b.append(t(x + 106, 140, d, c["ink"], 12))
    b.append(
        t(474, 214, "Client and server follow the protocol. The protocol is the agreement between them.", c["mute"], 14)
    )
    return svg(
        948,
        240,
        "".join(b),
        c,
        "Protocol, client, server and API",
        "Four cards: the protocol is the agreement; the client is the AI app; the server is your program; "
        "an API is a service's door.",
    )


def main() -> None:
    """Write every diagram in both themes next to this script."""
    for name, fn in (("login-flow", login_flow), ("architecture", architecture), ("mcp-layers", layers)):
        for theme, c in THEMES.items():
            (OUT / f"{name}-{theme}.svg").write_text(fn(c), encoding="utf-8")
    print("diagrams written to", OUT)


if __name__ == "__main__":
    main()
