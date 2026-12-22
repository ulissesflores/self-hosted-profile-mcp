# 0010. What the integrity seal covers

Status: Accepted

## Context

`make_provenance.py` computes one SHA-256 (the `chain_hash`) over the repository's files. A seal is only
useful if it can be published, timestamped and later checked by someone else without it changing under their
feet. Two things pull in opposite directions: the technical note and the README must quote the seal, and the
DOIs and timestamps that make the release citable can only exist after the seal is fixed. If those files were
inside the seal, every citation would change the hash it cites.

## Decision

The seal covers what *runs or decides behavior*: `src/`, `tests/`, `scripts/`, `fuzz/`, `examples/`,
`ablation/`, `data/`, `deploy/`, `.github/`, `colab/`, `LICENSES/`, `pyproject.toml`, `uv.lock`, `.python-version`, `LICENSE`,
`run_all.py` and `make_provenance.py`.

It does not cover what *describes or certifies*: `docs/` (including the paper and the research trail),
`assets/`, `timestamps/`, `output/`, every `README*`, `CITATION.cff`, `codemeta.json`, `.zenodo.json`, `.bestpractices.json`,
`.gitignore`, `REUSE.toml`, `NOTICE`, `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` and `REPRODUCIBILITY.md`.

A few files outside the seal are read by checks: the tests run the example under `docs/mcp-in-8-lines/` and read
`assets/brand/facts.json`, and the CI step `reuse lint` reads `REUSE.toml`. A change to them can change the result of
those checks, not the `chain_hash`.

`make_provenance.py --verify` recomputes the `chain_hash` and the digest of every sealed file and compares them with
`output/provenance.json`. It does not check the list of outside files in that JSON, nor `output/hash-chain.md`, a
readable copy of the same manifest; both are regenerated with it and committed together.

The two lists live in `make_provenance.py` (`INSIDE`, `OUTSIDE`). A test walks `git ls-files` and fails if any
path is in neither list or in both, so a new file cannot silently escape the decision. Another test pins the
boundary: changing a byte of `README.md` keeps the hash; changing a byte under `src/` changes it and turns
`--verify` red.

After the seal is frozen for a release (and timestamped, when a stamp is made), nothing inside it changes until the tag. Metadata that
must change afterwards (DOIs, the Zenodo record's state, the paper) is outside by construction, so adding it is a
check of the same hash, not a new seal.

## Alternatives considered

- Seal everything: every DOI or typo fix in the README would break the timestamped hash.
- Seal only `src/`: tests and workflows decide what "passes" means and must be pinned too.
- Re-seal after each metadata change: the published hash would stop matching what was timestamped.

## Consequences

- Documentation can be improved after release without invalidating the seal; so can a wrong sentence, which is
  why the seal must not be read as "the documentation is correct".
- Tests that depend on outside files (for example the documented 8-line example) are still run, but editing
  those files does not change the `chain_hash`.
- The test count quoted in the READMEs depends on the tracked files only through the sealed test suite;
  the privacy scan is one test case on purpose, so adding outside files does not change the count.

## Amendment (2026-12-21)

Before any seal was published, two folders were added to the inside list: `ablation/` (the patch that removes the
owner gate, [ADR 0013](0013-paper-numbers-and-declared-ablation.md)) and `data/` (measurements the paper quotes,
the threat matrix, the prior-art table). They decide what the paper may claim, so they are pinned like code.
`assets/figures/` stays outside: the figures are derived from `data/` by a sealed script.

