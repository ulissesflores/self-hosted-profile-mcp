# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Tests for the one-line section descriptions shown on the consent screen and in the panel."""

import json
from pathlib import Path

from profile_mcp.consent_ui import consent_block
from profile_mcp.descriptions import description_line, load_descriptions

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "descriptions.json"
SECTIONS = ["01-about-me", "02-contacts", "03-work", "04-infrastructure", "05-preferences"]


def test_example_file_covers_the_sections_with_sensitivity():
    """Cover every example section with the expected sensitivity and attention flags."""
    d = load_descriptions(EXAMPLE)
    assert set(SECTIONS) <= set(d)
    assert d["04-infrastructure"]["sensitivity"] == "high" and d["04-infrastructure"]["attention"]
    assert d["02-contacts"]["attention"] and d["02-contacts"]["sensitivity"] == "medium"
    assert d["01-about-me"]["sensitivity"] == "low" and not d["01-about-me"]["attention"]


def test_block_shows_description_under_each_box_and_warns_on_sensitive_ones():
    """Show each description under its checkbox and warn on sensitive sections only."""
    html = consent_block("App", "app.example", SECTIONS, [], load_descriptions(EXAMPLE))
    assert html.count('name="sec"') == 5 and html.count("Sensitivity:") == 5
    assert "ATTENTION:" in html and html.count("ATTENTION:") == 2
    assert "checked" not in html  # nothing pre-ticked
    # the description comes right after the label of its own section
    i = html.index('value="04-infrastructure"')
    assert "A map of your own setup" in html[i : i + 700]


def test_section_without_description_shows_only_the_name():
    """Show only the section name when it has no description."""
    html = consent_block("App", "app.example", ["99-new"], [], load_descriptions(EXAMPLE))
    assert "99-new" in html and "Sensitivity" not in html
    assert description_line({}, "01-about-me") == ""


def test_broken_or_missing_file_does_not_crash(tmp_path):
    """Return no descriptions for a missing or invalid file, and drop invalid entries."""
    assert load_descriptions(None) == {}
    assert load_descriptions(tmp_path / "does-not-exist.json") == {}
    bad = tmp_path / "x.json"
    bad.write_text("{not json")
    assert load_descriptions(bad) == {}
    bad.write_text(
        json.dumps(
            {
                "01": {"text": "t", "sensitivity": "invented"},
                "02": "x",
                "03": {"text": "<b>ok</b>", "sensitivity": "low"},
            }
        )
    )
    d = load_descriptions(bad)
    assert list(d) == ["03"]
    line = description_line(d, "03")
    assert "&lt;b&gt;" in line and "<b>" not in line  # escaped


def test_file_that_is_not_an_object_is_ignored(tmp_path):
    """Ignore a descriptions file whose top level is not an object."""
    f = tmp_path / "list.json"
    f.write_text(json.dumps([{"text": "t", "sensitivity": "low"}]))
    assert load_descriptions(f) == {}
