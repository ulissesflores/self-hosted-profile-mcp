# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""One-line description per section (consent screen and panel).

The texts live in a JSON file the owner points to with PROFILE_DESCRIPTIONS_FILE, not inside the profile
Markdown: the public server only reads sections, it never lets them describe themselves. A section with
no entry shows only its name.
"""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

_SENSITIVITY = {"low", "medium", "high"}


def load_descriptions(path: Path | None) -> dict[str, dict]:
    """{section: {text, sensitivity, attention}}. Any defect in the file = {} (only names appear)."""
    if path is None:
        return {}
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    out: dict[str, dict] = {}
    for name, d in raw.items():
        if not (isinstance(name, str) and isinstance(d, dict)):
            continue
        text, sens = d.get("text"), d.get("sensitivity")
        if isinstance(text, str) and text.strip() and sens in _SENSITIVITY:
            out[name] = {"text": text.strip()[:300], "sensitivity": sens, "attention": d.get("attention") is True}
    return out


def description_line(descriptions: dict[str, dict], section: str) -> str:
    """Escaped HTML line under a checkbox; '' if the section has no description."""
    d = descriptions.get(section)
    if d is None:
        return ""
    warn = "<strong>ATTENTION:</strong> " if d["attention"] else ""
    return (
        f'<small style="display:block;margin:0 0 6px 22px;color:#444">{warn}{escape(d["text"])} '
        f"Sensitivity: {escape(d['sensitivity'])}.</small>"
    )
