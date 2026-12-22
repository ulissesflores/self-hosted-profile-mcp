# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""The replication notebook stops on a disagreement instead of printing numbers next to a failed check."""

import json
from pathlib import Path

NOTEBOOK = Path(__file__).resolve().parent.parent / "colab" / "replication.ipynb"


def _code_cells() -> list[str]:
    """Return the source of every code cell of the notebook, one string per cell."""
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    return ["".join(c["source"]) for c in cells if c["cell_type"] == "code"]


def _cell_with(marker: str) -> str:
    """Return the one code cell that contains ``marker``."""
    found = [src for src in _code_cells() if marker in src]
    assert len(found) == 1, f"expected exactly one code cell with {marker!r}, found {len(found)}"
    return found[0]


def test_the_notebook_names_the_reference_it_checks_and_says_it_may_be_a_tag_or_a_sha():
    """Define ``REF`` in a parameter cell that tells the reader a tag or a commit SHA is accepted."""
    cell = _cell_with("REF =")
    assert 'REF = "v1.0.0"' in cell
    assert "tag or a commit SHA" in cell


def test_the_seal_cell_asserts_that_the_computed_hash_equals_the_recorded_one():
    """Fail the seal cell with ``assert`` when the recomputed ``chain_hash`` differs from the recorded one."""
    cell = _cell_with("provenance.json")
    assert "assert computed == recorded" in cell


def test_the_measurements_cell_checks_the_exit_code_before_it_prints_the_table():
    """Run the verifier with ``subprocess.run`` and assert on its exit code before the first row is printed."""
    cell = _cell_with("verify_paper_numbers.py")
    assert "subprocess.run(" in cell and 'cwd="repo"' in cell
    assert not any(line.lstrip().startswith("!") for line in cell.splitlines()), "a shell escape hides the exit code"
    check, table = cell.find("assert proc.returncode == 0"), cell.find("print(f'")
    assert check != -1 and table != -1 and check < table
    assert "stops if the verifier disagrees" in cell


def test_no_cell_runs_a_shell_command_whose_failure_would_be_ignored():
    """Run every command through ``subprocess.run(check=True)``, never a ``!`` shell escape.

    A ``!`` line that fails does not stop the notebook, so a failed clone, checkout or test run would let
    the later cells report on the wrong state.
    """
    for cell in _code_cells():
        assert not any(line.lstrip().startswith("!") for line in cell.splitlines()), cell
        code = "\n".join(line for line in cell.splitlines() if not line.lstrip().startswith("#"))
        if "subprocess.run(" in code and "verify_paper_numbers" not in code:
            assert code.count("subprocess.run(") == code.count("check=True"), cell
