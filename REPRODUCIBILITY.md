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
| Signed commits and tags | The maintainer's SSH key signed them (GitHub's key, for the squash commits it creates on `main`) | `git log --show-signature`, `git verify-tag` ([for a release](docs/verifying.md#build-attestation)) |
| Build attestation of the wheel and sdist | They were built by this repository's CI from a given commit; every successful CI run on `main` records one | `gh attestation verify` with the commit and workflow pinned ([docs/verifying.md](docs/verifying.md#build-attestation)) |

## Two ways to check

- **Track 1 (light, minutes):** `uv sync --frozen && uv run python run_all.py`, or open `colab/replication.ipynb` in Google
  Colab, which clones the repository and checks out the tag or commit named by `REF` in its parameter cell (`v1.1.0` by default, which works once that tag exists;
  before it, set `REF` to an earlier tag, such as `v1.0.0`, or to a commit SHA) and recomputes the seal by
  itself. The seal check needs a git checkout: it lists files with `git ls-files`.
- **Track 2 (full):** Track 1, then the seal-2 checks above: verify the signed tag, then verify the attestation of
  each build file and compare the source commit it reports with the tag's commit, as
  [docs/verifying.md](docs/verifying.md#build-attestation) explains.

## What cannot be re-run

- The build attestations depend on GitHub's attestation service. You verify the record; you do not repeat the event.
- The real sign-in with GitHub and with an AI app needs your own accounts and a live server. The test suite
  exercises the same code paths with a stub identity provider; it does not call GitHub.
- Two manual walk-throughs in a real browser (the second with a simulated sign-in) found and then confirmed the
  fix for a consent and revocation defect. They are observations kept in
  [docs/browser-walk-2026-12-21.md](docs/browser-walk-2026-12-21.md), with what they do not prove; the
  automated trace of that fix is `tests/test_browser_origin.py`.
- The seal says the sealed files of a checkout match the recorded `chain_hash`, not that the documentation around them
  is right. To tie it to a release, compare it with the `chain_hash` of the signed tag's commit.
