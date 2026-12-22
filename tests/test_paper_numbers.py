# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Every number the paper cites is read from a committed output, and the scripts that produce them still agree."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import verify_paper_numbers as vpn  # noqa: E402

COMMITTED = json.loads((ROOT / "data" / "paper_numbers.json").read_text(encoding="utf-8"))
VALUE = {row["id"]: row["value"] for row in COMMITTED["numbers"]}


def test_every_number_matches_its_output_and_its_hashes():
    """Check each listed number against the file it is read from, and the SHA-256 of that file and its script."""
    assert vpn.problems(COMMITTED) == []
    assert {row["id"] for row in COMMITTED["numbers"]} == {n[0] for n in vpn.NUMBERS} | {"tests.collected"}


def test_the_measurements_reproduce_from_the_code():
    """Recompute every measurement; each must equal its committed output byte for byte."""
    assert vpn.rerun() == []


def test_the_ablation_patch_still_applies_to_the_source(tmp_path):
    """Fail when the source drifts away from the patch, so the ablation cannot rot unnoticed."""
    shutil.copytree(ROOT / "src", tmp_path / "src", ignore=shutil.ignore_patterns("__pycache__"))
    patch = ROOT / "ablation" / "no-owner-gate.patch"
    done = subprocess.run(
        ["git", "apply", "--check", "--unsafe-paths", str(patch)], cwd=tmp_path, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr


def test_the_claims_the_paper_makes_hold_in_the_numbers():
    """State the claims in words and check them against the numbers (the gate hides everything, its removal hides nothing)."""
    v = VALUE
    # with the owner gate, an anonymous visitor reads nothing about the profile, and the page does not depend on it
    assert v["surface.with_gate.names_visible"] == 0
    assert v["surface.with_gate.tokens_visible"] == 0
    assert v["surface.with_gate.checkboxes"] == 0
    assert v["surface.with_gate.page_bytes_min"] == v["surface.with_gate.page_bytes_max"]
    # with the gate removed (ablation), the same visitor reads every name and every description token
    assert v["surface.without_gate.names_visible"] == v["surface.sections"]
    assert v["surface.without_gate.tokens_visible"] == v["surface.terms_possible"]
    assert v["surface.without_gate.checkboxes"] == v["surface.sections"]
    assert v["surface.without_gate.page_bytes_min"] > v["surface.with_gate.page_bytes_max"]
    # the measurement walks the real chain /register -> /authorize -> /consent, with no transaction planted in the store
    assert v["surface.stages_exercised"] == v["surface.stages_existing"] == 3
    # with the gate, the page an anonymous visitor reads has the same content for every profile (a digest of the body
    # with the transaction id masked); without it, each profile gives a different page
    assert v["surface.with_gate.body_distinct"] == 1
    assert v["surface.without_gate.body_distinct"] == v["surface.profiles"]
    # the ablation removes the display gate only: approving without a session is refused either way
    assert v["surface.with_gate.post_approve_status"] == v["surface.without_gate.post_approve_status"] == 403
    # every one of the anonymous approvals, not only the first listed
    surface = json.loads((ROOT / "data" / "surface.json").read_text(encoding="utf-8"))
    assert all(surface[build]["post_approve_status"] == [403] for build in ("with_gate", "without_gate"))
    # the threat matrix accounts for every threat exactly once
    parts = ("covered", "partial", "inherited", "out_of_scope")
    assert sum(v[f"threats.{p}"] for p in parts) == v["threats.total"] == 11
    # fuzzing: the CI job runs the targets the code defines, and the local replay finds no failure
    fuzz = json.loads((ROOT / "data" / "fuzz.json").read_text(encoding="utf-8"))
    assert fuzz["ci_targets_match_code"] is True
    assert v["fuzz.local_replay_failures"] == 0
    assert v["fuzz.ci_runs_total"] == v["fuzz.ci_runs_per_target"] * v["fuzz.targets"]
    # prior art: every row says where it was read and when
    rows = json.loads((ROOT / "data" / "prior-art.json").read_text(encoding="utf-8"))["rows"]
    assert len(rows) == v["prior_art.rows"] and all(r["url"].startswith("https://") and r["read_on"] for r in rows)
