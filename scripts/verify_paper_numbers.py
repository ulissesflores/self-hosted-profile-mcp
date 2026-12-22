# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Keep every number the paper cites tied to the script that produces it and to the file it is read from.

``data/paper_numbers.json`` lists each number with its value, the script that computes it, the output file and
the key it is read from, and the SHA-256 of both files. The list of numbers lives in :data:`NUMBERS` below; the
values are always *read* from the output files, never typed. A hash proves the files did not change; it does not
prove the script produces the number, so ``--rerun`` also recomputes every measurement and compares it with the
committed output.

Inputs: ``data/*.json`` written by the ``scripts/measure_*.py`` scripts. Outputs: ``data/paper_numbers.json``.
Run::

    uv run python scripts/verify_paper_numbers.py --write    # rebuild data/paper_numbers.json
    uv run python scripts/verify_paper_numbers.py --verify   # hashes and values match the files
    uv run python scripts/verify_paper_numbers.py --rerun    # also recompute every measurement

Status: post hoc; every number is a measurement of the committed code, not a pre-registered prediction.
Author: Carlos Ulisses Flores (ORCID 0000-0002-6034-7765). Repository:
https://github.com/ulissesflores/self-hosted-profile-mcp
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "paper_numbers.json"
SURFACE, FUZZ, THREATS = "scripts/measure_surface.py", "scripts/measure_fuzz.py", "scripts/measure_threats.py"
MEASURES = (SURFACE, FUZZ, THREATS)

# (id, claim, unit, script, output file, key in the output; "#len" counts the items of a list)
NUMBERS = (
    (
        "surface.profiles",
        "random profiles the surface was measured on",
        "profiles",
        SURFACE,
        "data/surface.json",
        "with_gate.seeds",
    ),
    (
        "surface.sections",
        "sections in those profiles",
        "sections",
        SURFACE,
        "data/surface.json",
        "with_gate.sections_total",
    ),
    (
        "surface.terms_possible",
        "description tokens in those profiles",
        "tokens",
        SURFACE,
        "data/surface.json",
        "with_gate.tokens_possible_total",
    ),
    (
        "surface.with_gate.names_visible",
        "section names an anonymous visitor reads, gate on",
        "names",
        SURFACE,
        "data/surface.json",
        "with_gate.names_visible_total",
    ),
    (
        "surface.with_gate.tokens_visible",
        "description tokens an anonymous visitor reads, gate on",
        "tokens",
        SURFACE,
        "data/surface.json",
        "with_gate.tokens_visible_total",
    ),
    (
        "surface.with_gate.checkboxes",
        "section checkboxes in the page, gate on",
        "checkboxes",
        SURFACE,
        "data/surface.json",
        "with_gate.checkboxes_total",
    ),
    (
        "surface.with_gate.page_bytes_min",
        "smallest anonymous consent page, gate on",
        "bytes",
        SURFACE,
        "data/surface.json",
        "with_gate.get_bytes_min",
    ),
    (
        "surface.with_gate.page_bytes_max",
        "largest anonymous consent page, gate on",
        "bytes",
        SURFACE,
        "data/surface.json",
        "with_gate.get_bytes_max",
    ),
    (
        "surface.stages_exercised",
        "stages of the chain /register, /authorize, /consent that ran for every profile",
        "stages",
        SURFACE,
        "data/surface.json",
        "with_gate.stages_exercised",
    ),
    (
        "surface.stages_existing",
        "stages of that chain",
        "stages",
        SURFACE,
        "data/surface.json",
        "with_gate.stages#len",
    ),
    (
        "surface.with_gate.body_distinct",
        "distinct anonymous consent pages across the profiles (random ids masked), gate on",
        "pages",
        SURFACE,
        "data/surface.json",
        "with_gate.body_distinct",
    ),
    (
        "surface.without_gate.body_distinct",
        "distinct anonymous consent pages across the profiles (random ids masked), gate removed",
        "pages",
        SURFACE,
        "data/surface.json",
        "without_gate.body_distinct",
    ),
    (
        "surface.with_gate.post_approve_status",
        "answer to an approval posted without a session, gate on",
        "HTTP status",
        SURFACE,
        "data/surface.json",
        "with_gate.post_approve_status.0",
    ),
    (
        "surface.without_gate.names_visible",
        "section names an anonymous visitor reads, gate removed",
        "names",
        SURFACE,
        "data/surface.json",
        "without_gate.names_visible_total",
    ),
    (
        "surface.without_gate.tokens_visible",
        "description tokens an anonymous visitor reads, gate removed",
        "tokens",
        SURFACE,
        "data/surface.json",
        "without_gate.tokens_visible_total",
    ),
    (
        "surface.without_gate.checkboxes",
        "section checkboxes in the page, gate removed",
        "checkboxes",
        SURFACE,
        "data/surface.json",
        "without_gate.checkboxes_total",
    ),
    (
        "surface.without_gate.page_bytes_min",
        "smallest anonymous consent page, gate removed",
        "bytes",
        SURFACE,
        "data/surface.json",
        "without_gate.get_bytes_min",
    ),
    (
        "surface.without_gate.page_bytes_max",
        "largest anonymous consent page, gate removed",
        "bytes",
        SURFACE,
        "data/surface.json",
        "without_gate.get_bytes_max",
    ),
    (
        "surface.without_gate.post_approve_status",
        "answer to an approval posted without a session, gate removed",
        "HTTP status",
        SURFACE,
        "data/surface.json",
        "without_gate.post_approve_status.0",
    ),
    (
        "threats.total",
        "threats named on the MCP security page",
        "threats",
        THREATS,
        "data/threats.json",
        "threats_total",
    ),
    (
        "threats.covered",
        "threats covered by tests listed in the matrix",
        "threats",
        THREATS,
        "data/threats.json",
        "covered",
    ),
    ("threats.partial", "threats partly covered, gaps listed", "threats", THREATS, "data/threats.json", "partial"),
    (
        "threats.inherited",
        "threats the project relies on the framework for, not tested here",
        "threats",
        THREATS,
        "data/threats.json",
        "inherited",
    ),
    (
        "threats.out_of_scope",
        "threats the page puts on clients or other deployments",
        "threats",
        THREATS,
        "data/threats.json",
        "out_of_scope",
    ),
    (
        "threats.tests_cited",
        "distinct tests cited as evidence",
        "tests",
        THREATS,
        "data/threats.json",
        "distinct_tests_cited",
    ),
    (
        "threats.protocol_revision",
        "MCP protocol revision of the page",
        "revision",
        THREATS,
        "data/threats.json",
        "protocol_revision",
    ),
    ("threats.consulted", "date the page was read", "date", THREATS, "data/threats.json", "consulted"),
    ("fuzz.targets", "fuzz targets", "targets", FUZZ, "data/fuzz.json", "target_count"),
    ("fuzz.property_tests", "Hypothesis property tests", "tests", FUZZ, "data/fuzz.json", "property_tests"),
    (
        "fuzz.ci_runs_per_target",
        "executions per target configured in CI",
        "executions",
        FUZZ,
        "data/fuzz.json",
        "ci_runs_per_target",
    ),
    (
        "fuzz.ci_runs_total",
        "executions configured in CI, all targets",
        "executions",
        FUZZ,
        "data/fuzz.json",
        "ci_runs_total_configured",
    ),
    (
        "fuzz.local_replay_executions",
        "seeded random inputs replayed locally",
        "executions",
        FUZZ,
        "data/fuzz.json",
        "local_replay_executions_total",
    ),
    (
        "fuzz.local_replay_failures",
        "failures in that local replay",
        "failures",
        FUZZ,
        "data/fuzz.json",
        "local_replay_failures_total",
    ),
    (
        "prior_art.rows",
        "projects and documents in the prior-art table",
        "rows",
        "scripts/verify_paper_numbers.py",
        "data/prior-art.json",
        "rows#len",
    ),
)


def sha256(rel: str) -> str:
    """Return the SHA-256 of the repository file at ``rel``."""
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


def lookup(rel: str, key: str):
    """Read ``key`` (dotted path, integers index lists, ``#len`` counts a list) from the JSON file ``rel``."""
    node = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    count = key.endswith("#len")
    for part in key.removesuffix("#len").split("."):
        node = node[int(part)] if isinstance(node, list) else node[part]
    return len(node) if count else node


def collected_tests() -> int:
    """Return the number of tests pytest collects (parametrised cases counted one by one)."""
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "-p", "no:logging"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return int(re.search(r"(\d+) tests? collected", out).group(1))


def build() -> dict:
    """Return the content of ``data/paper_numbers.json`` computed from the files in the working tree."""
    rows = [
        {
            "id": i,
            "claim": claim,
            "value": lookup(out, key),
            "unit": unit,
            "script": script,
            "script_sha256": sha256(script),
            "output": out,
            "output_sha256": sha256(out),
            "key": key,
        }
        for i, claim, unit, script, out, key in NUMBERS
    ]
    rows.append(
        {
            "id": "tests.collected",
            "claim": "tests pytest collects (parametrised cases counted one by one)",
            "value": collected_tests(),
            "unit": "tests",
            "script": "scripts/verify_paper_numbers.py",
            "script_sha256": sha256("scripts/verify_paper_numbers.py"),
            "output": "(computed by `pytest --collect-only`)",
            "output_sha256": "",
            "key": "",
        }
    )
    return {"schema": 1, "numbers": rows}


def problems(committed: dict) -> list[str]:
    """Return what differs between the committed file and the working tree; empty means they agree."""
    fresh = build()
    if committed == fresh:
        return []
    old = {r["id"]: r for r in committed.get("numbers", [])}
    out = [f"{i}: missing from data/paper_numbers.json" for i in (r["id"] for r in fresh["numbers"]) if i not in old]
    for r in fresh["numbers"]:
        if r["id"] in old and old[r["id"]] != r:
            fields = [k for k in r if old[r["id"]].get(k) != r[k]]
            out.append(f"{r['id']}: differs in {', '.join(fields)}")
    return out or ["data/paper_numbers.json differs from the working tree"]


def rerun() -> list[str]:
    """Recompute every measurement and return the ones that differ from their committed output."""
    bad = []
    for script in MEASURES:
        res = subprocess.run([sys.executable, str(ROOT / script), "--check"], cwd=ROOT, capture_output=True, text=True)
        if res.returncode:
            bad.append(f"{script}: {res.stdout.strip() or res.stderr.strip()}")
    return bad


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point; return the process exit code."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="rewrite data/paper_numbers.json")
    ap.add_argument("--verify", action="store_true", help="check hashes and values against the files")
    ap.add_argument("--rerun", action="store_true", help="with --verify, also recompute every measurement")
    args = ap.parse_args(argv)
    if args.write:
        OUT.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
        print(f"wrote {OUT.relative_to(ROOT)}")
        return 0
    bad = problems(json.loads(OUT.read_text(encoding="utf-8")))
    if args.rerun:
        bad += rerun()
    print("\n".join(bad) if bad else "paper numbers: verified")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
