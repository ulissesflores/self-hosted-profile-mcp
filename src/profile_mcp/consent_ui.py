# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""HTML block with the section checkboxes, injected into FastMCP's /consent screen.

No JavaScript: the page's CSP is default-src 'none'.
"""

from __future__ import annotations

from html import escape

from .descriptions import description_line
from .redirects import clean_name


def consent_block(
    app_name: str, host: str, sections: list[str], checked: list[str], descriptions: dict[str, dict] | None = None
) -> str:
    """Return the fieldset with one checkbox per section, naming the app and its return domain.

    ``checked`` lists the sections shown already ticked; every inserted value is HTML-escaped.
    """
    already = set(checked)
    descriptions = descriptions or {}
    rows = "".join(
        f'<label style="display:block;margin:6px 0"><input type="checkbox" name="sec" '
        f'value="{escape(s, quote=True)}"{" checked" if s in already else ""} /> {escape(s)}</label>'
        f"{description_line(descriptions, s)}"
        for s in sections
    )
    return (
        '<fieldset style="margin:16px 0;padding:12px;border:1px solid #888;border-radius:6px">'
        "<legend><strong>What this app may read from the profile</strong></legend>"
        f"<p>App declared: <strong>{escape(clean_name(app_name))}</strong><br />"
        f"Return domain: <strong>{escape(host)}</strong></p>"
        "<p>Tick only the sections it may see. Nothing is ticked by default. "
        "With no box ticked the app does not connect.</p>"
        f"{rows}</fieldset>"
    )
