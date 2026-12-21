# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""The release version is one number, in the package, the metadata files, the wheel and the source archive."""

import importlib.util
import io
import tarfile
import tomllib
import zipfile
from pathlib import Path

import profile_mcp

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("check_dist_version", ROOT / "scripts" / "check_dist_version.py")
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)

VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]


def _core_metadata(version: str) -> str:
    """Return a minimal core-metadata document that records ``version``."""
    return f"Metadata-Version: 2.4\nName: self-hosted-profile-mcp\nVersion: {version}\n"


def _fake_dist(folder: Path, wheel_version: str, sdist_version: str) -> None:
    """Write a minimal wheel and source archive that record the given versions."""
    with zipfile.ZipFile(folder / "x-py3-none-any.whl", "w") as z:
        z.writestr("profile_mcp-x.dist-info/METADATA", _core_metadata(wheel_version))
    with tarfile.open(folder / "x.tar.gz", "w:gz") as t:
        data = _core_metadata(sdist_version).encode()
        info = tarfile.TarInfo("x/PKG-INFO")
        info.size = len(data)
        t.addfile(info, io.BytesIO(data))


def test_the_package_reports_the_version_the_project_declares():
    """Read ``__version__`` from the installed package metadata and compare it with ``pyproject.toml``."""
    assert profile_mcp.__version__ == VERSION


def test_the_release_version_has_no_pre_release_suffix():
    """Keep ``1.0.0`` plain: the ``rc1`` suffix belongs only to the tag name and the archive record of the candidate."""
    assert VERSION == "1.0.0"


def test_metadata_files_declare_the_same_version():
    """Read all three metadata files through the checker and expect one value."""
    assert set(check.declared_versions().values()) == {VERSION}


def test_checker_accepts_a_build_with_matching_versions(tmp_path, capsys):
    """Report agreement when wheel, source archive and metadata files carry one version."""
    _fake_dist(tmp_path, VERSION, VERSION)
    assert check.main([str(tmp_path)]) == 0
    assert "versions agree" in capsys.readouterr().out


def test_checker_rejects_a_stale_wheel_or_sdist(tmp_path):
    """Fail when either artifact still carries another version."""
    _fake_dist(tmp_path, "0.1.0", VERSION)
    assert check.main([str(tmp_path)]) == 1
    _fake_dist(tmp_path, VERSION, "0.9.9")
    assert check.main([str(tmp_path)]) == 1
