# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Citation and archive metadata agree with each other and with the package, in every phase of a release."""

import json
import re
import tomllib
import unicodedata
import urllib.parse
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


class _UniqueKeyLoader(yaml.SafeLoader):
    """A YAML loader that refuses a mapping with a repeated key, which would otherwise keep only the last value."""

    def construct_mapping(self, node, deep=False):
        """Build the mapping after checking that no key repeats."""
        keys = [self.construct_object(key, deep=deep) for key, _ in node.value]
        assert len(keys) == len(set(keys)), f"repeated key in a YAML mapping: {keys}"
        return super().construct_mapping(node, deep)


def _unique_keys(pairs: list) -> dict:
    """Build a JSON object after checking that no key repeats."""
    keys = [key for key, _ in pairs]
    assert len(keys) == len(set(keys)), f"repeated key in a JSON object: {keys}"
    return dict(pairs)


CFF = yaml.load((ROOT / "CITATION.cff").read_text(encoding="utf-8"), Loader=_UniqueKeyLoader)
CODEMETA = json.loads((ROOT / "codemeta.json").read_text(encoding="utf-8"), object_pairs_hook=_unique_keys)
ZENODO = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"), object_pairs_hook=_unique_keys)
VERSION = PYPROJECT["project"]["version"]
ORCID = "0000-0002-6034-7765"


def test_versions_agree_across_package_citation_and_codemeta():
    """Use one version string in ``pyproject.toml``, ``CITATION.cff`` and ``codemeta.json``."""
    assert CFF["version"] == VERSION
    assert CODEMETA["version"] == VERSION


def test_zenodo_metadata_is_closed_or_open_with_the_release_version():
    """Accept ``.zenodo.json`` only in a valid state.

    States: ``closed`` with the package version, or ``open`` with the package version or that version plus
    ``-rc1``. Whether the record may stay ``-rc1`` is a separate test, which looks at the citation files.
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
    assert CODEMETA["license"] == "https://spdx.org/licenses/MIT"
    assert ZENODO["license"] == "mit"


def test_the_repository_url_is_the_same_everywhere():
    """Point CITATION.cff and codemeta.json at the one canonical repository address."""
    canonical = "https://github.com/ulissesflores/self-hosted-profile-mcp"
    assert CFF["repository-code"] == CODEMETA["codeRepository"] == canonical
    assert CFF.get("url", canonical) == canonical


def test_title_and_description_are_the_same_text_in_all_three_files():
    """Lock one title and one description across ``.zenodo.json``, ``CITATION.cff`` and ``codemeta.json``.

    The archive integration takes the record of a release from ``.zenodo.json``; the citation files must say the same.
    """
    assert ZENODO["title"] == CFF["title"] == CODEMETA["name"]
    squashed = " ".join(CFF["abstract"].split())
    assert ZENODO["description"] == CODEMETA["description"] == squashed


LICENCE_NOTE = (
    "The software is released under the MIT License, except the code of conduct, which is the Contributor "
    "Covenant text under CC BY 4.0. "
    "The accompanying report, when published, is released under CC BY 4.0 in its own records."
)


NOTICE_LICENSING = (
    "Code and documentation are released under the MIT License (see LICENSE), except the code of conduct "
    "(CODE_OF_CONDUCT.md and its translations in docs/community/), which is the Contributor Covenant text under "
    "CC-BY-4.0 (see LICENSES/CC-BY-4.0.txt and REUSE.toml). Documents and figures of the technical note, when "
    "published, are released under CC-BY-4.0 (see docs/adr/0011-licenses-mit-code-cc-by-documents.md)."
)


def test_an_open_archive_record_carries_exactly_the_licence_note():
    """Require, once ``access_right`` is ``open``, the licence note word for word, and NOTICE's licensing paragraph."""
    if ZENODO["access_right"] == "open":
        assert ZENODO["notes"] == LICENCE_NOTE
    paragraphs = [" ".join(p.split()) for p in (ROOT / "NOTICE").read_text(encoding="utf-8").split("\n\n")]
    assert paragraphs[1] == NOTICE_LICENSING  # after the name and copyright block


def test_the_archive_record_names_its_publisher_with_the_key_the_archive_reads():
    """Name the publisher under ``imprint_publisher`` and never under a top-level ``publisher`` key.

    The archive ignores a top-level ``publisher`` key in ``.zenodo.json``. A software record of the same laboratory
    whose ``.zenodo.json`` used ``imprint_publisher`` (10.5281/zenodo.25517862) shows the laboratory as its publisher.
    This test checks only the local file; the publisher of this repository's record is checked after archiving.
    """
    assert ZENODO.get("imprint_publisher") == "Codex Hash Research Laboratory"
    assert "publisher" not in ZENODO


ARCHIVE_DOI = re.compile(r"^10\.5281/zenodo\.[0-9]+$")
# The forms an archive DOI may take in a citation file: bare, with ``doi:``, or behind the DOI resolver.
ARCHIVE_REF = re.compile(r"(?:doi:\s*|https?://(?:dx\.)?doi\.org/)?(10\.5281/zenodo\.[0-9]+)")


def _archive_dois_in_citation_files() -> tuple[set[str], set[str]]:
    """Return the archive DOIs declared in the identifier fields of ``CITATION.cff`` and ``codemeta.json``.

    CITATION.cff: the software's own ``doi`` and ``identifiers`` of ``type: doi`` (not ``preferred-citation``).
    codemeta.json: ``identifier`` as a string, a ``PropertyValue`` object (its ``value`` a string or a JSON-LD
    ``{"@value": ...}`` object), or a list of either; any other shape fails the test.

    A value is percent-decoded (at most 20 passes, or the test fails) and read in any case. An archive DOI counts
    only in one of the forms of ``ARCHIVE_REF``: ``10.5281/zenodo.<digits>`` bare, after ``doi:``, or after
    ``http(s)://doi.org/`` or ``http(s)://dx.doi.org/``, with nothing but whitespace around it. Any other value that
    mentions the archive prefix ``10.5281`` fails the test instead of being skipped, in any spelling a URL parser
    would repair: control characters dropped, percent-encoding undone, compatibility forms folded, and up to three
    separators between ``10`` and ``5281``. So does such a value in a CITATION.cff identifier of another type or in
    any other field of either file, except the fields that cite other works (``preferred-citation`` and
    ``references`` in CITATION.cff; ``referencePublication``, ``citation`` and ``relatedLink`` in codemeta.json).
    A landing-page URL that does not mention the prefix is not a DOI.
    """

    def decoded(value: str) -> str:
        """Undo nested percent-encoding, at most 20 passes, and lower the case."""
        for _ in range(20):
            once = urllib.parse.unquote(value)
            if once == value:
                break
            value = once
        assert urllib.parse.unquote(value) == value, f"identifier still percent-encoded after 20 decodings: {value!r}"
        return value.lower()

    def detected(value: str) -> bool:
        """Whether a value mentions the archive's DOI prefix ``10.5281`` in any spelling a URL parser would repair."""
        for _ in range(21):  # each pass: drop the controls URLs discard, then decode, then fold compatibility forms
            once = unicodedata.normalize("NFKC", urllib.parse.unquote(re.sub(r"[\x00-\x1f\x7f]", "", value)))
            if once == value:
                break
            value = once
        return re.search(r"10\W{0,3}5281", value) is not None

    def bare(value: str) -> str:
        """Return the archive DOI a value names in one of the accepted forms; refuse the archive prefix in any other."""
        value = decoded(value).strip()
        accepted = ARCHIVE_REF.fullmatch(value)
        assert accepted or not detected(value), f"archive DOI outside the accepted forms: {value!r}"
        return accepted.group(1) if accepted else value

    def strings(node: object, path: tuple = ()) -> list[tuple[tuple, str]]:
        """Every string in a parsed file, with the keys and indices that lead to it."""
        if isinstance(node, dict):
            return [x for k, v in node.items() for x in strings(v, (*path, k))]
        if isinstance(node, list):
            return [x for i, v in enumerate(node) for x in strings(v, (*path, i))]
        return [(path, node)] if isinstance(node, str) else []

    def read_by_the_identifier_reader(data: object, path: tuple) -> bool:
        """Whether the reader below consumes the string at ``path``: the exact value paths, never a sibling."""
        if data is CFF:
            if path == ("doi",):
                return True
            return (
                len(path) == 3
                and path[0] == "identifiers"
                and path[2] == "value"
                and CFF["identifiers"][path[1]].get("type") == "doi"
            )
        rest = path[1:] if path and path[0] == "identifier" else None
        if rest is None:
            return False
        if rest and isinstance(rest[0], int) and isinstance(CODEMETA["identifier"], list):
            rest = rest[1:]
        return rest in ((), ("value",), ("value", "@value"))

    # An archive DOI in any string the reader does not consume fails the test, except where the files cite other works.
    for data, others in (
        (CFF, {"preferred-citation", "references"}),
        (CODEMETA, {"referencePublication", "citation", "relatedLink"}),
    ):
        for path, text in strings(data):
            if path and path[0] in others or read_by_the_identifier_reader(data, path):
                continue
            if detected(text):
                raise AssertionError(f"archive DOI outside the identifier fields: {path} = {text!r}")

    def archive(values: set[str]) -> set[str]:
        """Keep the archive DOIs, after checking their syntax."""
        found = {v for v in values if v.startswith("10.5281/")}
        bad = {v for v in found if not ARCHIVE_DOI.match(v)}
        assert not bad, bad
        return found

    cff = set()
    if CFF.get("doi"):
        cff.add(bare(str(CFF["doi"])))
    for ident in CFF.get("identifiers", []):
        if ident.get("type") == "doi":
            cff.add(bare(str(ident["value"])))
    raw = CODEMETA.get("identifier", [])
    items = raw if isinstance(raw, list) else [raw]
    codemeta = set()
    for item in items:
        value = item
        if isinstance(item, dict):
            assert item.get("@type") == "PropertyValue", f"unsupported identifier in codemeta.json: {item!r}"
            value = item.get("value")
            if isinstance(value, dict):  # JSON-LD value object: {"@value": "..."}
                assert set(value) == {"@value"}, f"unsupported identifier value in codemeta.json: {item!r}"
                value = value["@value"]
        assert isinstance(value, str) and value.strip(), f"unsupported identifier in codemeta.json: {item!r}"
        codemeta.add(bare(value))
    return archive(cff), archive(codemeta)


def test_the_release_candidate_version_is_dropped_once_the_citation_carries_a_doi():
    """Allow ``-rc1`` in ``.zenodo.json`` only while no citation file declares an archive DOI.

    The release candidate is archived first, which creates the record's concept DOI. The final release declares
    that DOI in the identifier fields of both ``CITATION.cff`` and ``codemeta.json``: once either declares one, both
    must declare the same archive DOIs and the archive record must carry the package version itself; and an open
    record with the package version must have them. This checks the files against each other; that the DOI is this
    record's concept DOI is checked against the archive at release time.
    """
    cff, codemeta = _archive_dois_in_citation_files()
    if cff or codemeta:
        assert cff == codemeta
        assert ZENODO["version"] == VERSION
    if ZENODO["access_right"] == "open" and ZENODO["version"] == VERSION:
        assert cff and cff == codemeta, "the final release cites the archive DOI in both citation files"
