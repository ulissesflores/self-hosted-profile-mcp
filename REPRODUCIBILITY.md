# Reproducibility

This repository makes two different promises, and keeps them apart.

## Seal 1: derivation you can re-run

Every sealed file (code, tests, workflows, the dependency lock; the exact list is
[ADR 0010](docs/adr/0010-seal-scope.md)) is hashed into one `chain_hash`. Anyone can recompute it from a clone.

```bash
git clone https://github.com/ulissesflores/self-hosted-profile-mcp.git && cd self-hosted-profile-mcp
git checkout <tag>
uv sync --frozen
uv run python run_all.py        # tests, then the seal; must end with "provenance verified: chain_hash <digest>"
```

`python3 make_provenance.py --verify` alone checks only the seal, with no dependencies installed.
Seed values and sampled inputs used by the tests are fixed in the test files, so the numbers do not drift between
runs or machines.

## Seal 2: evidence frozen in time

Some facts cannot be re-derived, only checked against a record made at the time:

| Evidence | What it proves | How to check |
|---|---|---|
| OpenTimestamps and RFC 3161 stamps in `timestamps/` | The `chain_hash` existed no later than the stamp | `ots verify`, `openssl ts -verify` (see [docs/verifying.md](docs/verifying.md)) |
| Signed tag and signed commits | The maintainer made them | `git verify-tag`, `git log --show-signature` |
| Release assets with a build attestation | The wheel and sdist were built by this repository's CI from the tagged commit | `gh attestation verify` |

## Two ways to check

- **Track 1 (light, minutes):** `uv sync --frozen && uv run pytest -q`, or open `colab/replication.ipynb` in Google
  Colab, which clones the tagged version and recomputes the seal by itself.
- **Track 2 (full):** Track 1, then the seal-2 checks above on a downloaded release.

## What cannot be re-run

- The timestamps and attestations depend on external services (Bitcoin, a timestamping authority, GitHub). You
  verify the record; you do not repeat the event.
- The real sign-in with GitHub and with an AI app needs your own accounts and a live server. The test suite
  exercises the same code paths with a stub identity provider; it does not call GitHub.
- Two manual walk-throughs in a real browser (the second with a simulated sign-in) found and then confirmed the
  fix for a consent and revocation defect. They are observations kept in
  [docs/browser-walk-2026-12-21.md](docs/browser-walk-2026-12-21.md), with what they do not prove; the
  automated trace of that fix is `tests/test_browser_origin.py`.
- The seal says the files are the ones that were tested, not that the documentation around them is right.
