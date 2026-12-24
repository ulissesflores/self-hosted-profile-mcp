# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Count the fuzz targets, the property tests and the executions the project runs on untrusted input.

What it reports, and how each number is obtained:

- ``targets``: the names in ``fuzz/targets.py`` (``TARGETS``), and whether the CI fuzz job runs exactly those.
- ``ci_runs_per_target``: the ``-runs=N`` value written in ``.github/workflows/ci.yml``. This is the *configured*
  number: the Atheris job runs only on Linux in CI and is not executed by this script.
- ``local_replay``: every target is fed ``LOCAL_RUNS`` pseudo-random inputs from a fixed seed, in this process;
  the number of inputs and of failures is counted. This is a smoke test, not coverage-guided fuzzing.
- ``property_tests``: functions with a decorator named ``given`` in the ``test_*.py`` files of ``tests/``.

Outputs: ``data/fuzz.json`` (``--write``) or a comparison with it (``--check``). Run::

    uv run python scripts/measure_fuzz.py --check

Status: post hoc measurement; the claims it supports are keys ``fuzz.*`` in ``data/paper_numbers.json``.
Author: Carlos Ulisses Flores (ORCID 0000-0002-6034-7765). Repository:
https://github.com/ulissesflores/self-hosted-profile-mcp
"""

from __future__ import annotations

import argparse
import ast
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "fuzz.json"
CI = ROOT / ".github" / "workflows" / "ci.yml"
TESTS = ROOT / "tests"
LOCAL_RUNS = 5000
LOCAL_SEED = 20261221
MAX_INPUT = 400  # bytes


def ci_fuzz_step() -> tuple[list[str], int]:
    """Return the targets and the ``-runs`` value of the fuzz step in the CI workflow."""
    text = CI.read_text(encoding="utf-8")
    loop = re.search(r"for target in ([a-z_ ]+); do", text)
    runs = re.search(r"fuzz/run\.py \"\$target\" -runs=(\d+)", text)
    if not loop or not runs:
        raise RuntimeError("the fuzz step of ci.yml has an unexpected shape")
    return loop.group(1).split(), int(runs.group(1))


def property_tests() -> int:
    """Count the decorators named ``given`` on functions in the ``test_*.py`` files."""
    trees = [ast.parse(p.read_text(encoding="utf-8")) for p in sorted(TESTS.glob("test_*.py"))]
    count = 0
    for node in (n for tree in trees for n in ast.walk(tree)):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            for dec in node.decorator_list:
                call = dec.func if isinstance(dec, ast.Call) else dec
                if getattr(call, "id", getattr(call, "attr", "")) == "given":
                    count += 1
    return count


def replay(targets: dict) -> dict:
    """Feed every target ``LOCAL_RUNS`` seeded pseudo-random inputs and count executions and failures."""
    out = {}
    for name in sorted(targets):
        rng = random.Random(f"{LOCAL_SEED}:{name}")
        failures = 0
        for _ in range(LOCAL_RUNS):
            data = rng.randbytes(rng.randint(0, MAX_INPUT))
            try:
                targets[name](data)
            except Exception:  # an invariant breaking is a finding, whatever the exception type
                failures += 1
        out[name] = {"executions": LOCAL_RUNS, "failures": failures}
    return out


def measure() -> dict:
    """Return the fuzzing numbers described in the module docstring."""
    sys.path.insert(0, str(ROOT / "fuzz"))
    import targets as fuzz_targets

    names = sorted(fuzz_targets.TARGETS)
    ci_names, ci_runs = ci_fuzz_step()
    return {
        "targets": names,
        "target_count": len(names),
        "ci_runs_per_target": ci_runs,
        "ci_runs_total_configured": ci_runs * len(ci_names),
        "ci_targets_match_code": sorted(ci_names) == names,
        "local_replay": (rep := replay(fuzz_targets.TARGETS)),
        "local_replay_executions_total": sum(r["executions"] for r in rep.values()),
        "local_replay_failures_total": sum(r["failures"] for r in rep.values()),
        "local_replay_seed": LOCAL_SEED,
        "property_tests": property_tests(),
    }


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point; return the process exit code."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="rewrite data/fuzz.json")
    ap.add_argument("--check", action="store_true", help="exit 1 if the recomputed result differs from the file")
    args = ap.parse_args(argv)
    text = json.dumps(measure(), indent=2, sort_keys=True) + "\n"
    if args.write:
        OUT.write_text(text, encoding="utf-8")
        print(f"wrote {OUT.relative_to(ROOT)}")
        return 0
    if args.check:
        same = OUT.read_text(encoding="utf-8") == text
        print("fuzz: matches data/fuzz.json" if same else "fuzz: DIFFERS from data/fuzz.json")
        return 0 if same else 1
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
