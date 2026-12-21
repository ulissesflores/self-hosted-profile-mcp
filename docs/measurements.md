# Measurements behind the technical note

Every number the note quotes is produced by a script in [`scripts/`](../scripts), written to a file in
[`data/`](../data), and listed in [`data/paper_numbers.json`](../data/paper_numbers.json). Nothing is typed by
hand. The reasoning is in [ADR 0013](adr/0013-paper-numbers-and-declared-ablation.md).

| Question | Script | Output | What it does |
|---|---|---|---|
| What can an anonymous visitor read on the consent screen? | [`measure_surface.py`](../scripts/measure_surface.py) | `data/surface.json` | Builds the server for 20 random profiles (fixed seeds, high-entropy section names and descriptions), asks for `/consent` with no cookie and counts the names and description tokens that appear, the checkboxes and the page size. Runs twice: on the code as it is, and on a copy with [`ablation/no-owner-gate.patch`](../ablation/no-owner-gate.patch) applied. |
| Which MCP threats do tests cover? | [`measure_threats.py`](../scripts/measure_threats.py) | `data/threats.json` | Checks [`data/threat-matrix.json`](../data/threat-matrix.json) (eleven threats of the MCP security page, revision 2026-07-28, read 2026-12-21) against the test suite: every test id must exist; "covered" needs tests and no gap. |
| How much fuzzing runs? | [`measure_fuzz.py`](../scripts/measure_fuzz.py) | `data/fuzz.json` | Counts the targets and property tests, reads the executions configured in CI, and replays seeded random inputs locally. |
| What exists already? | (hand-read) | [`data/prior-art.json`](../data/prior-art.json) | Six projects and documents, each with the date it was read. A small sample, not a survey. |
| Do the figures say what the data say? | [`make_figures.py`](../scripts/make_figures.py) | `assets/figures/*.svg` | Draws both figures from the files above. |

## What the surface measurement does and does not show

With the owner gate the page is the same 284 bytes for every profile and contains no section name or
description. With the gate removed, the same request returns every name and description. The measurement is an
**ablation** of one design decision: no earlier public version exists to compare with. It does not say how
likely anyone is to find the screen; the residual risk that remains with the gate (a link to a connection an
attacker started in their own account) is written in [ADR 0009](adr/0009-sections-only-after-owner-login.md).

## Check everything

```bash
uv run python scripts/verify_paper_numbers.py --verify --rerun   # prints "paper numbers: verified"
```

The same check runs inside `uv run pytest` (`tests/test_paper_numbers.py`).
