# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Compute and verify the integrity seal (``chain_hash``) of this repository.

The seal is one SHA-256 over every tracked file that is *inside* the seal scope: code, tests, workflows,
dependency lock, license texts. Files that are *outside* (README, documentation, paper, timestamps, metadata
written after the fact) are listed for information and never change the hash. The split is decided by
:data:`INSIDE` and :data:`OUTSIDE` below and explained in ``docs/adr/0010-seal-scope.md``; a test fails if a
tracked path is in neither list, or in both.

Inputs: the files git tracks (``git ls-files``). Outputs: ``output/provenance.json`` and ``output/hash-chain.md``
(both outside the seal).

Run::

    python3 make_provenance.py            # write the two output files
    python3 make_provenance.py --verify   # recompute and compare; exit 1 on any difference
    python3 make_provenance.py --hash     # print the chain_hash only

Status: the seal is recomputed in every change that touches a sealed file, and frozen once at
release time (and timestamped, when a stamp is made). Author: Carlos Ulisses Flores (ORCID 0000-0002-6034-7765).
Repository: https://github.com/ulissesflores/self-hosted-profile-mcp
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT_JSON = ROOT / "output" / "provenance.json"
OUT_MD = ROOT / "output" / "hash-chain.md"
SCOPE_VERSION = 1

# Directory prefixes (end with "/") and exact file names. A path is classified by the first list it matches.
INSIDE = (
    "src/",
    "tests/",
    "scripts/",
    "fuzz/",
    "examples/",
    "ablation/",
    "data/",
    "deploy/",
    ".github/",
    "colab/",
    "LICENSES/",
    "pyproject.toml",
    "uv.lock",
    ".python-version",
    "LICENSE",
    "run_all.py",
    "make_provenance.py",
)
OUTSIDE = (
    "docs/",
    "assets/",
    "timestamps/",
    "output/",
    "README",
    "CITATION.cff",
    "codemeta.json",
    ".zenodo.json",
    ".bestpractices.json",
    ".gitignore",
    "REUSE.toml",
    "NOTICE",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "REPRODUCIBILITY.md",
)


def tracked() -> list[str]:
    """Return the paths git tracks, sorted, relative to the repository root."""
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return sorted(n for n in out.decode().split("\0") if n)


def _matches(path: str, patterns: tuple[str, ...]) -> bool:
    """Return whether ``path`` equals a pattern, sits under a ``dir/`` pattern, or starts a ``README`` pattern."""
    for p in patterns:
        if p.endswith("/") and path.startswith(p):
            return True
        if path == p or (p == "README" and path.startswith("README")):
            return True
    return False


def classify(path: str) -> str | None:
    """Return ``"inside"`` or ``"outside"`` for a tracked path, or ``None`` when it is in neither list or in both."""
    inside, outside = _matches(path, INSIDE), _matches(path, OUTSIDE)
    if inside == outside:
        return None
    return "inside" if inside else "outside"


def sha256(path: Path) -> str:
    """Return the SHA-256 hex digest of a file."""
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def compute() -> dict:
    """Return ``{"chain_hash", "inside", "outside", ...}`` for the tracked files of the working tree.

    Raises
    ------
    SystemExit
        If a tracked path is unclassified (in neither list, or in both) or a sealed file is missing.
    """
    inside: dict[str, str] = {}
    outside: list[str] = []
    for name in tracked():
        kind = classify(name)
        if kind is None:
            raise SystemExit(f"unclassified path (add it to INSIDE or OUTSIDE, not both): {name}")
        if kind == "outside":
            outside.append(name)
        else:
            if not (ROOT / name).is_file():
                raise SystemExit(f"sealed file is tracked but missing: {name}")
            inside[name] = sha256(ROOT / name)
    manifest = "".join(f"{digest}  {name}\n" for name, digest in sorted(inside.items()))
    return {
        "scope_version": SCOPE_VERSION,
        "algorithm": "sha256 over the 'digest  path' lines of the files inside the seal, in path order",
        "chain_hash": hashlib.sha256(manifest.encode()).hexdigest(),
        "inside_count": len(inside),
        "inside": inside,
        "outside": outside,
    }


def write() -> int:
    """Write ``output/provenance.json`` and ``output/hash-chain.md`` and print the seal."""
    data = compute()
    OUT_JSON.parent.mkdir(exist_ok=True)
    OUT_JSON.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = [
        "# Hash chain",
        "",
        f"`chain_hash`: `{data['chain_hash']}`",
        "",
        "SHA-256 over the `digest  path` lines of the files inside the seal, in path order "
        f"({data['inside_count']} files). Recompute with `python3 make_provenance.py --verify`.",
        "",
        "## Inside the seal",
        "",
        *[f"- `{digest}`  {name}" for name, digest in sorted(data["inside"].items())],
        "",
        "## Informational (NOT hashed)",
        "",
        *[f"- {name}" for name in data["outside"]],
        "",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"chain_hash {data['chain_hash']}  ({data['inside_count']} sealed files)")
    return 0


def verify() -> int:
    """Recompute the seal and compare it with ``output/provenance.json``; print every difference."""
    recorded = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    now = compute()
    old, new = recorded["inside"], now["inside"]
    changed = sorted(n for n in old.keys() & new.keys() if old[n] != new[n])
    added, removed = sorted(new.keys() - old.keys()), sorted(old.keys() - new.keys())
    for tag, names in (("CHANGED", changed), ("ADDED", added), ("REMOVED", removed)):
        for name in names:
            print(f"{tag}  {name}")
    if recorded["chain_hash"] != now["chain_hash"] or changed or added or removed:
        print(f"provenance MISMATCH: recorded {recorded['chain_hash']} != computed {now['chain_hash']}")
        return 1
    print(f"provenance verified: chain_hash {now['chain_hash']}")
    return 0


def main() -> int:
    """Parse the command line and run the requested mode."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--verify", action="store_true", help="recompute and compare with output/provenance.json")
    g.add_argument("--hash", action="store_true", help="print the chain_hash and nothing else")
    a = ap.parse_args()
    if a.hash:
        print(compute()["chain_hash"])
        return 0
    return verify() if a.verify else write()


if __name__ == "__main__":
    sys.exit(main())
