# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Write (or verify) a SHA256SUMS file for every file tracked by git, plus any build output in dist/.

Run: python3 scripts/make_checksums.py --out dist/SHA256SUMS
     python3 scripts/make_checksums.py --verify dist/SHA256SUMS
The format is the one `sha256sum -c` understands, so a user can check it without this script.
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sha256(path: Path) -> str:
    """Return the SHA-256 of a file, read in 1 MiB chunks."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def files() -> list[str]:
    """Return the sorted repo-relative names of the tracked files and the build output in dist/."""
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    names = [n for n in tracked.decode().split("\0") if n]
    built = [str(p.relative_to(ROOT)) for p in sorted((ROOT / "dist").glob("*")) if p.name != "SHA256SUMS"]
    return sorted(set(names + built))


def write(out: Path) -> int:
    """Write the checksum file in ``sha256sum`` format and return the exit code."""
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{sha256(ROOT / n)}  {n}\n" for n in files() if (ROOT / n).is_file()]
    out.write_text("".join(lines), encoding="utf-8")
    print(f"{len(lines)} files -> {out}")
    return 0


def verify(sums: Path) -> int:
    """Check each listed file against its digest; return 1 if any differ or are missing, else 0."""
    bad = 0
    for line in sums.read_text(encoding="utf-8").splitlines():
        digest, _, name = line.partition("  ")
        if name.startswith("dist/") and not (ROOT / name).exists():
            continue  # build output exists only after `uv build`; a fresh checkout has no dist/
        ok = (ROOT / name).is_file() and sha256(ROOT / name) == digest
        if not ok:
            print(f"FAILED  {name}")
            bad += 1
    print("all files match" if not bad else f"{bad} file(s) differ")
    return 1 if bad else 0


def main() -> int:
    """Parse the command line and write or verify the checksum file."""
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--out", type=Path)
    g.add_argument("--verify", type=Path)
    a = ap.parse_args()
    return write(a.out) if a.out else verify(a.verify)


if __name__ == "__main__":
    sys.exit(main())
