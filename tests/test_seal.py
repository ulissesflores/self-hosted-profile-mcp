# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""The integrity seal covers exactly what ADR 0010 says, and every tracked path is classified."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import make_provenance as mp  # noqa: E402

needs_git = pytest.mark.skipif(
    shutil.which("git") is None or not (ROOT / ".git").exists(), reason="needs a git checkout"
)


@needs_git
def test_every_tracked_path_is_inside_or_outside_the_seal_never_neither_or_both():
    """Fail when a new file is in neither list of ``make_provenance.py``, or in both."""
    unclassified = [n for n in mp.tracked() if mp.classify(n) is None]
    assert not unclassified, f"add these to INSIDE or OUTSIDE: {unclassified}"


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("src/profile_mcp/core.py", "inside"),
        ("uv.lock", "inside"),
        (".github/workflows/ci.yml", "inside"),
        ("README.md", "outside"),
        ("README.pt-BR.md", "outside"),
        ("docs/paper/en.pdf", "outside"),
        ("timestamps/seal.ots", "outside"),
        ("CITATION.cff", "outside"),
        (".zenodo.json", "outside"),
        ("CODE_OF_CONDUCT.md", "outside"),
        ("docs/community/CONTRIBUTING.pt-BR.md", "outside"),
        (".github/ISSUE_TEMPLATE/bug_report.yml", "inside"),
        ("output/provenance.json", "outside"),
        ("something-new.txt", None),
    ],
)
def test_classification_examples(path, expected):
    """Classify representative paths as the decision record says."""
    assert mp.classify(path) == expected


def _mini_repo(tmp_path: Path) -> Path:
    """Build a throwaway git repository holding the seal script, one sealed file and one outside file."""
    repo = tmp_path / "mini"
    (repo / "src").mkdir(parents=True)
    shutil.copy(ROOT / "make_provenance.py", repo / "make_provenance.py")
    (repo / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    (repo / "README.md").write_text("hello\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    return repo


def _run(repo: Path, *args: str) -> subprocess.CompletedProcess:
    """Run the copied ``make_provenance.py`` inside the throwaway repository."""
    return subprocess.run([sys.executable, "make_provenance.py", *args], cwd=repo, capture_output=True, text=True)


@needs_git
def test_the_seal_boundary_outside_changes_keep_the_hash_inside_changes_break_it(tmp_path):
    """Keep the hash when the README changes; change it, and fail ``--verify``, when a sealed file changes."""
    repo = _mini_repo(tmp_path)
    assert _run(repo).returncode == 0
    sealed = json.loads((repo / "output" / "provenance.json").read_text())["chain_hash"]
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)

    (repo / "README.md").write_text("hello, edited\n", encoding="utf-8")
    ok = _run(repo, "--verify")
    assert ok.returncode == 0 and sealed in ok.stdout

    (repo / "src" / "a.py").write_text("x = 2\n", encoding="utf-8")
    bad = _run(repo, "--verify")
    assert bad.returncode == 1 and "CHANGED  src/a.py" in bad.stdout
    assert _run(repo, "--hash").stdout.strip() != sealed


@needs_git
def test_an_unclassified_file_stops_the_seal(tmp_path):
    """Refuse to compute a seal while a tracked file is in neither list."""
    repo = _mini_repo(tmp_path)
    (repo / "stray.bin").write_bytes(b"\0")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    r = _run(repo)
    assert r.returncode != 0 and "unclassified path" in r.stderr


@needs_git
def test_the_committed_seal_matches_the_tree():
    """Verify ``output/provenance.json`` against the files in this checkout."""
    r = subprocess.run(
        [sys.executable, str(ROOT / "make_provenance.py"), "--verify"], cwd=ROOT, capture_output=True, text=True
    )
    assert r.returncode == 0, r.stdout
