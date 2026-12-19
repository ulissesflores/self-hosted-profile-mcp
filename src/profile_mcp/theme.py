# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Dark theme for the panel and the consent screen.

Static CSS in <style> only (both pages already allow style-src 'unsafe-inline'); no JavaScript.
"""

_COMMON = (
    ":root{color-scheme:dark}"
    "a{color:#8ab4f8!important}"
    "small{color:#aab1bd!important}"
    "button{background:#2b3140!important;color:#e6e8ec!important;border:1px solid #4a5163!important;"
    "border-radius:6px;padding:6px 12px;cursor:pointer}"
    "button:hover{background:#363d50!important}"
    "table{border-collapse:collapse}th,td{border-bottom:1px solid #2c313a;padding:4px 8px;text-align:left}"
    "input,textarea{background:#12151b;color:#e6e8ec;border:1px solid #4a5163;border-radius:4px}"
)

# panel: its own page, without the FastMCP styles
PANEL_CSS = (
    "<style>" + _COMMON +
    "body{background:#0f1115!important;color:#e6e8ec!important}"
    "h1,h2,h3,strong,legend{color:#f3f4f6!important}"
    "section,fieldset{border-color:#3a404a!important;background:#161a21}"
    "</style>"
)

# consent: overrides the fixed (light) colors of the FastMCP page
CONSENT_CSS = (
    "<style>" + _COMMON +
    "body{background:#0f1115!important;color:#e6e8ec!important}"
    ".container{background:#181b21!important;border-color:#2c313a!important;box-shadow:none!important}"
    ".container *:not(button):not(a){color:#e6e8ec!important;border-color:#3a404a!important}"
    ".container small{color:#aab1bd!important}"
    ".container div,.container details,.container summary,.container section,.container pre,.container code,"
    ".container fieldset,.container table{background:#1f2430!important}"
    ".container .btn-approve{background:#10b981!important;color:#06130d!important;border:none!important}"
    ".container .btn-deny{background:#4b5563!important;color:#fff!important;border:none!important}"
    "</style>"
)
