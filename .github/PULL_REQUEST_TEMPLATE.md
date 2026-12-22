## What changes, and why

<!-- Two or three lines. Link the issue if there is one. -->

## Checks

- [ ] `uv run python run_all.py   # must end with: provenance verified`
- [ ] `uv run python scripts/verify_paper_numbers.py --verify --rerun`
- [ ] `uv run ruff format --check . && uv run ruff check . && uv run interrogate -c pyproject.toml`
- [ ] I did not edit `output/provenance.json` or `output/hash-chain.md` by hand; the seal is recomputed with `uv run python make_provenance.py` after `git add` of every new or removed file (it reads `git ls-files`)
- [ ] A number, a claim or a behaviour changed: the test that locks it changed too
- [ ] No secret, token, personal path or e-mail address in the diff

By contributing you agree that your contribution is licensed under the license of the files it changes: MIT, except the
code of conduct (CC BY 4.0). `NOTICE` and `REUSE.toml` say which applies to each file.
