# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""The release checksum file lists exactly the wheel and the sdist, and ``sha256sum -c --strict`` accepts it."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "make_checksums.py"


def _run(*args: str) -> subprocess.CompletedProcess:
    """Run ``scripts/make_checksums.py`` with ``args`` and capture its output."""
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


def test_assets_manifest_has_exactly_two_lines(tmp_path):
    """List only the wheel and the sdist, by name, and satisfy ``sha256sum -c --strict``."""
    (tmp_path / "p-1.0.0-py3-none-any.whl").write_bytes(b"wheel")
    (tmp_path / "p-1.0.0.tar.gz").write_bytes(b"sdist")
    (tmp_path / "notes.txt").write_bytes(b"not an asset")
    out = tmp_path / "SHA256SUMS"
    assert _run("--assets", str(tmp_path), "--out", str(out)).returncode == 0
    lines = out.read_text().splitlines()
    assert sorted(line.split("  ")[1] for line in lines) == ["p-1.0.0-py3-none-any.whl", "p-1.0.0.tar.gz"]
    assert lines[0].split("  ")[0] == hashlib.sha256(b"sdist" if "tar" in lines[0] else b"wheel").hexdigest()
    sums = shutil.which("sha256sum")
    if sums:
        ok = subprocess.run([sums, "-c", "--strict", "SHA256SUMS"], cwd=tmp_path, capture_output=True, text=True)
        assert ok.returncode == 0, ok.stderr


@pytest.mark.parametrize("files", [["a.whl"], ["a.tar.gz"], ["a.whl", "b.whl", "a.tar.gz"], []])
def test_assets_manifest_refuses_anything_but_one_wheel_and_one_sdist(tmp_path, files):
    """Refuse a folder that does not hold exactly one wheel and one sdist."""
    for f in files:
        (tmp_path / f).write_bytes(b"x")
    assert _run("--assets", str(tmp_path), "--out", str(tmp_path / "SHA256SUMS")).returncode != 0
