# Measurements behind the technical note

Every number listed in [`data/paper_numbers.json`](../data/paper_numbers.json), with two exceptions, is produced by
a script in [`scripts/`](../scripts) and written to a file in [`data/`](../data). The exceptions are the test count,
which pytest's collection gives, and the number of related projects and documents: their list,
[`data/prior-art.json`](../data/prior-art.json), was compiled by hand, and the verifier counts its rows and checks its SHA-256.
The reasoning is in [ADR 0013](adr/0013-paper-numbers-and-declared-ablation.md).

| Question | Script | Output | What it does |
|---|---|---|---|
| What can an anonymous visitor read on the consent screen? | [`measure_surface.py`](../scripts/measure_surface.py) | `data/surface.json` | Builds the server for 20 random profiles (fixed seeds, high-entropy section names and descriptions) and walks the real chain with an anonymous in-process HTTP client: `POST /register`, `GET /authorize` (the redirect carries the transaction id the server made), `GET /consent`, `POST /consent`. The client's return address is allowed beforehand; no client or transaction is planted in the store, and the run stops if registration or the authorization redirect does not answer as expected; the statuses of the consent requests are recorded. It counts the names and description tokens in the page, the checkboxes, the size, and keeps a SHA-256 of the body with the transaction id, the client id and the CSRF token masked where present. Runs twice: on the code as it is, and on a copy with [`ablation/no-owner-gate.patch`](../ablation/no-owner-gate.patch) applied. |
| Which MCP threats do tests cover? | [`measure_threats.py`](../scripts/measure_threats.py) | `data/threats.json` | Checks [`data/threat-matrix.json`](../data/threat-matrix.json) (eleven threats of the MCP security page, revision 2026-07-28, read 2026-12-21) against the test suite: every test id must exist; "covered" needs tests and no gap; a threat whose attack needs something this server does not have (a handle returned by a tool) is "out of scope" with the reason. |
| How much fuzzing runs? | [`measure_fuzz.py`](../scripts/measure_fuzz.py) | `data/fuzz.json` | Counts the targets and property tests, reads the executions configured in CI, and replays seeded random inputs locally. |
| What exists already? | (hand-read) | [`data/prior-art.json`](../data/prior-art.json) | Six projects and documents, each with the date it was read. A small sample, not a survey. |
| Do the figures say what the data say? | [`make_figures.py`](../scripts/make_figures.py) | `assets/figures/*.svg` | Draws both figures from the files above. |

## What the surface measurement does and does not show

With the owner gate the page has 333 bytes for each of the 20 profiles tested, with identical client metadata and a
new client ID per registration (one masked digest for all 20), and contains no section name or description of those
profiles. With the gate removed, an equivalent request returns every name and description of the profile, and the
page differs for each of the 20 profiles (20 digests). The measurement is an
**ablation** of one design decision: no earlier public version lacks the gate. It does not say how
likely anyone is to find the screen; the residual risk that remains with the gate (a link to a connection an
attacker started in their own account) is written in [ADR 0009](adr/0009-sections-only-after-owner-login.md).

## Check everything

```bash
uv run python scripts/verify_paper_numbers.py --verify --rerun   # prints "paper numbers: verified"
```

The same check runs inside `uv run pytest` (`tests/test_paper_numbers.py`).
