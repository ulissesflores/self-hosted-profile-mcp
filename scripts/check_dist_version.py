# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Check that the built wheel and source archive carry the same version as the metadata files.

Inputs: a build folder holding one wheel and one source archive (default ``dist``).
Output: one line per source and ``versions agree: <version>``; exit 1 on any difference.
Run: ``python3 scripts/check_dist_version.py [dist]`` after ``uv build``.
"""

from __future__ import annotations

import json
import sys
import tarfile
import tomllib
import zipfile
from email.parser import Parser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def metadata_version(text: str) -> str:
    """Return the ``Version`` header of a core-metadata document (``METADATA`` or ``PKG-INFO``)."""
    return Parser().parsestr(text)["Version"]


def wheel_version(wheel: Path) -> str:
    """Return the version recorded inside a wheel."""
    with zipfile.ZipFile(wheel) as z:
        name = next(n for n in z.namelist() if n.endswith(".dist-info/METADATA"))
        return metadata_version(z.read(name).decode())


def sdist_version(sdist: Path) -> str:
    """Return the version recorded inside a source archive."""
    with tarfile.open(sdist) as t:
        name = next(n for n in t.getnames() if n.count("/") == 1 and n.endswith("/PKG-INFO"))
        member = t.extractfile(name)
        assert member is not None
        return metadata_version(member.read().decode())


def declared_versions(root: Path = ROOT) -> dict[str, str]:
    """Return the version each metadata file declares, keyed by file name."""
    cff = next(
        line.split(":", 1)[1].strip()
        for line in (root / "CITATION.cff").read_text(encoding="utf-8").splitlines()
        if line.startswith("version:")
    )
    return {
        "pyproject.toml": tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"],
        "CITATION.cff": cff,
        "codemeta.json": json.loads((root / "codemeta.json").read_text(encoding="utf-8"))["version"],
    }


def main(argv: list[str]) -> int:
    """Compare the build folder with the metadata files and report."""
    folder = Path(argv[0]) if argv else ROOT / "dist"
    (wheel,) = folder.glob("*.whl")
    (sdist,) = folder.glob("*.tar.gz")
    found = {**declared_versions(), wheel.name: wheel_version(wheel), sdist.name: sdist_version(sdist)}
    for name, version in found.items():
        print(f"{version:>8}  {name}")
    if len(set(found.values())) != 1:
        print("versions DIFFER")
        return 1
    print(f"versions agree: {next(iter(found.values()))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
