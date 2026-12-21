# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Write or verify two kinds of checksum file, both in the format `sha256sum -c` understands.

* Repository manifest: one line for every file tracked by git.
    python3 scripts/make_checksums.py --out repo-manifest/REPO-SHA256SUMS
    python3 scripts/make_checksums.py --verify repo-manifest/REPO-SHA256SUMS
* Release assets: exactly two lines, the wheel and the source archive found in a build folder.
    python3 scripts/make_checksums.py --assets dist --out dist/SHA256SUMS
    cd <folder with the downloaded assets> && sha256sum -c --strict SHA256SUMS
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
    return sorted(n for n in tracked.decode().split("\0") if n)


def asset_lines(folder: Path) -> list[str]:
    """Checksum lines for the one wheel and the one source archive in ``folder`` (names, not paths)."""
    wheels, sdists = sorted(folder.glob("*.whl")), sorted(folder.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        raise SystemExit(f"expected exactly one wheel and one sdist in {folder}, found {len(wheels)} and {len(sdists)}")
    return [f"{sha256(a)}  {a.name}\n" for a in (wheels[0], sdists[0])]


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
    ap.add_argument("--assets", type=Path, help="with --out: checksum only the wheel and sdist in this folder")
    a = ap.parse_args()
    if a.assets:
        if not a.out:
            ap.error("--assets needs --out")
        lines = asset_lines(a.assets)
        a.out.write_text("".join(lines), encoding="utf-8")
        print(f"{len(lines)} assets -> {a.out}")
        return 0
    return write(a.out) if a.out else verify(a.verify)


if __name__ == "__main__":
    sys.exit(main())
