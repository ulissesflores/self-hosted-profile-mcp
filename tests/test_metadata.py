# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Citation and archive metadata agree with each other and with the package, in every phase of a release."""

import json
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
CFF = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
CODEMETA = json.loads((ROOT / "codemeta.json").read_text(encoding="utf-8"))
ZENODO = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
VERSION = PYPROJECT["project"]["version"]
ORCID = "0000-0002-6034-7765"


def test_versions_agree_across_package_citation_and_codemeta():
    """Use one version string in ``pyproject.toml``, ``CITATION.cff`` and ``codemeta.json``."""
    assert CFF["version"] == VERSION
    assert CODEMETA["version"] == VERSION


def test_zenodo_metadata_is_closed_or_open_with_the_release_version():
    """Accept ``.zenodo.json`` only in a valid phase.

    Phases: ``closed`` (before any release), or ``open`` with the package version or that version plus ``-rc1``.
    """
    if ZENODO["access_right"] == "closed":
        assert ZENODO["version"] == VERSION
    else:
        assert ZENODO["access_right"] == "open"
        assert ZENODO["version"] in (VERSION, f"{VERSION}-rc1")


def test_the_author_is_written_the_same_way_everywhere():
    """Name the author in canonical form, with the ORCID, in all three metadata files."""
    author = CFF["authors"][0]
    assert (author["family-names"], author["given-names"]) == ("Flores", "Carlos Ulisses")
    assert author["orcid"] == f"https://orcid.org/{ORCID}"
    person = CODEMETA["author"][0]
    assert (person["familyName"], person["givenName"], person["@id"]) == ("Flores", "Carlos Ulisses", author["orcid"])
    creator = ZENODO["creators"][0]
    assert creator["name"] == "Flores, Carlos Ulisses" and creator["orcid"] == ORCID


def test_the_license_is_mit_in_every_file():
    """Declare MIT in the package, the citation, the codemeta record and the archive metadata."""
    assert PYPROJECT["project"]["license"] == "MIT"
    assert CFF["license"] == "MIT"
    assert CODEMETA["license"].endswith("/MIT")
    assert ZENODO["license"] == "mit"


def test_the_repository_url_is_the_same_everywhere():
    """Point CITATION.cff and codemeta.json at one repository address."""
    assert CFF["repository-code"] == CODEMETA["codeRepository"]


def test_title_and_description_are_the_same_text_in_all_three_files():
    """Lock one title and one description across ``.zenodo.json``, ``CITATION.cff`` and ``codemeta.json``.

    The archive integration takes the record of a release from ``.zenodo.json``; the citation files must say the same.
    """
    assert ZENODO["title"] == CFF["title"] == CODEMETA["name"]
    squashed = " ".join(CFF["abstract"].split())
    assert ZENODO["description"] == CODEMETA["description"] == squashed


LICENCE_NOTE = (
    "The software is released under the MIT License. "
    "The accompanying report, when published, is released under CC BY 4.0 in its own records."
)


def test_an_open_archive_record_carries_exactly_the_licence_note():
    """Require, once ``access_right`` is ``open``, the licence note word for word, matching ``NOTICE``."""
    if ZENODO["access_right"] == "open":
        assert ZENODO["notes"] == LICENCE_NOTE


def test_the_archive_record_names_its_publisher_with_the_key_the_archive_reads():
    """Name the publisher under ``imprint_publisher``, the key the archive maps to the record's publisher.

    The archive ignores a top-level ``publisher`` key in ``.zenodo.json``, so a record built from it would carry
    the archive's default publisher instead of the laboratory.
    """
    assert ZENODO.get("imprint_publisher") == "Codex Hash Research Laboratory"
    assert "publisher" not in ZENODO


def test_the_release_candidate_version_is_dropped_once_the_citation_carries_a_doi():
    """Allow ``-rc1`` in ``.zenodo.json`` only before the citation files carry a DOI.

    The release candidate is archived first to obtain the DOI; the final release adds that DOI to the citation
    files, and from then on the archive record must carry the package version itself.
    """
    citation_text = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    if "10.5281/zenodo." in citation_text or CFF.get("identifiers") or CFF.get("doi"):
        assert ZENODO["version"] == VERSION
