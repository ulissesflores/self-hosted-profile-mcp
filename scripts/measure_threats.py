# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Check the threat matrix against the test suite and count how many threats each status covers.

``data/threat-matrix.json`` maps the eleven named threats of the MCP "Security best practices" page (protocol
revision 2026-07-28, consulted 2026-12-21) to this project: a status, the tests that assert the behaviour and the
gaps that no test asserts. This script refuses a matrix that cannot be trusted:

- the matrix lists eleven distinct threats, each once, with a known status (the script does not read the page:
  that each row answers to a section of it rests on the two fields below, which a reader checks in the rendering);
- every threat names its section of the page (``guidance_section``, not empty) and the lines of that section in
  the rendering whose SHA-256 is ``source.markdown_sha256`` (``guidance_lines``, ``"a-b"`` with ``1 <= a <= b <=``
  :data:`PAGE_LINES`), so that a reader can find the passage a status answers to;
- every test id in ``evidence`` names a test function that exists in ``tests/``;
- ``covered`` has evidence and no gaps; ``partial`` has evidence and gaps; ``inherited`` and ``out_of_scope`` have
  no evidence and a gap that says why. An optional ``reading`` states how the project reads the page for that row.

Outputs: ``data/threats.json`` (counts by status and the number of distinct tests cited), written with
``--write`` and compared with ``--check``. Run::

    uv run python scripts/measure_threats.py --check

Status: post hoc mapping; the claims it supports are keys ``threats.*`` in ``data/paper_numbers.json``.
Author: Carlos Ulisses Flores (ORCID 0000-0002-6034-7765). Repository:
https://github.com/ulissesflores/self-hosted-profile-mcp
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATRIX = ROOT / "data" / "threat-matrix.json"
OUT = ROOT / "data" / "threats.json"
TESTS = ROOT / "tests"
EXPECTED = 11  # threats named on the page
# Newline-terminated lines of the .md rendering (digest source.markdown_sha256); the footer line after them is
# outside every range.
PAGE_LINES = 1001
LINES = re.compile(r"(\d+)-(\d+)")


def defined_tests() -> set[str]:
    """Return every ``<file>::<function>`` id for the test functions defined in ``tests/``."""
    found = set()
    for path in sorted(TESTS.glob("test_*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name.startswith("test_"):
                found.add(f"{path.name}::{node.name}")
    return found


def problems(matrix: dict) -> list[str]:
    """Return the reasons the matrix cannot be trusted; an empty list means it can."""
    out: list[str] = []
    known = defined_tests()
    statuses = set(matrix["statuses"])
    ids = [t["id"] for t in matrix["threats"]]
    if len(matrix["threats"]) != EXPECTED or len(set(ids)) != EXPECTED:
        out.append(f"expected {EXPECTED} distinct threats, found {len(matrix['threats'])} ({len(set(ids))} distinct)")
    for t in matrix["threats"]:
        tid, status = t["id"], t["status"]
        if status not in statuses:
            out.append(f"{tid}: unknown status {status!r}")
        if not str(t.get("guidance_section", "")).strip():
            out.append(f"{tid}: guidance_section is missing or empty")
        span = LINES.fullmatch(str(t.get("guidance_lines", "")))
        if not span or not 1 <= int(span[1]) <= int(span[2]) <= PAGE_LINES:
            out.append(f"{tid}: guidance_lines must be 'a-b' with 1 <= a <= b <= {PAGE_LINES}")
        out.extend(f"{tid}: no such test {e}" for e in t["evidence"] if e not in known)
        if status in {"covered", "partial"} and not t["evidence"]:
            out.append(f"{tid}: {status} needs evidence")
        if status in {"inherited", "out_of_scope"} and t["evidence"]:
            out.append(f"{tid}: {status} cannot cite tests")
        if status == "covered" and t["gaps"]:
            out.append(f"{tid}: covered cannot list gaps")
        if status != "covered" and not t["gaps"]:
            out.append(f"{tid}: {status} must say what is not asserted")
    return out


def measure() -> dict:
    """Return the counts for the matrix; raise ``ValueError`` if the matrix has problems."""
    matrix = json.loads(MATRIX.read_text(encoding="utf-8"))
    bad = problems(matrix)
    if bad:
        raise ValueError("; ".join(bad))
    count = Counter(t["status"] for t in matrix["threats"])
    return {
        "protocol_revision": matrix["source"]["protocol_revision"],
        "consulted": matrix["source"]["consulted"],
        "threats_total": len(matrix["threats"]),
        "covered": count["covered"],
        "partial": count["partial"],
        "inherited": count["inherited"],
        "out_of_scope": count["out_of_scope"],
        "distinct_tests_cited": len({e for t in matrix["threats"] for e in t["evidence"]}),
    }


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point; return the process exit code."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="rewrite data/threats.json")
    ap.add_argument("--check", action="store_true", help="exit 1 if the recomputed result differs from the file")
    args = ap.parse_args(argv)
    try:
        text = json.dumps(measure(), indent=2, sort_keys=True) + "\n"
    except ValueError as err:
        print(f"threats: matrix rejected: {err}")
        return 1
    if args.write:
        OUT.write_text(text, encoding="utf-8")
        print(f"wrote {OUT.relative_to(ROOT)}")
        return 0
    if args.check:
        same = OUT.read_text(encoding="utf-8") == text
        print("threats: matches data/threats.json" if same else "threats: DIFFERS from data/threats.json")
        return 0 if same else 1
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
