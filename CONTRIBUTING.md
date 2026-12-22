# Contributing

**English** · [Português (Brasil)](docs/community/CONTRIBUTING.pt-BR.md) · [Español](docs/community/CONTRIBUTING.es.md) · [Italiano](docs/community/CONTRIBUTING.it.md) · [עברית](docs/community/CONTRIBUTING.he.md)

Thanks for looking. This is a small project with a narrow goal: one person's profile, served safely to AI apps.
Changes that keep it small and keep the guarantees in the README true are the easiest to accept.

## Set up

```bash
git clone https://github.com/ulissesflores/self-hosted-profile-mcp.git && cd self-hosted-profile-mcp
uv sync
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run interrogate .      # every module, class and function has a docstring (numpy style)
```

Git, Python 3.13 and [uv](https://docs.astral.sh/uv/) are the only requirements. The tests need no network and no
GitHub account.

## Before you open a pull request

1. **Tests first.** A behaviour change comes with a test that fails without it. Anything that touches the
   filter, the consent flow or the panel needs a test for the denied case, not only the allowed one.
2. **Keep the guarantees.** Default deny, one account by numeric id, no content in the access log, a denied
   section looking like a missing one. If a change weakens one, it needs an ADR in `docs/adr/` that says why.
3. **No new moving parts without a second use.** Prefer the standard library and what is already a dependency.
4. **No personal data.** Use made-up names, `example.com` addresses and the generic example sections. A test
   (`tests/test_privacy.py`) scans the repository for common leaks.
5. **Generated files.** The banner, the finding cards and the diagrams are produced by code
   (`assets/brand/make_brand.py`, `docs/assets/make_diagrams.py`). Edit the generator, run it and commit the
   result; the numbers on the pictures are checked by tests.
6. **Docstrings.** Every module, class, method and function, tests included, has a numpy-style docstring
   with an imperative one-line summary. CI runs `ruff` (rule set `D`) and `interrogate` at 100%.
7. **Docs in English first.** Translations live in `README.<lang>.md` and must carry the same numbers and
   sections as the English README.

## Changing FastMCP

FastMCP is pinned on purpose ([ADR 0007](docs/adr/0007-pinned-fastmcp-private-attributes.md)). To bump it:
change the pin in `pyproject.toml`, run `uv lock`, run the whole suite, and read every failure before fixing
it; a failure may mean a hook changed shape.

## Commits

Short imperative title (about 50 characters), a body only when the reason is not obvious. Sign your commits if
you can (see [docs/verifying.md](docs/verifying.md)).

## Security

Do not open public issues for vulnerabilities; see [SECURITY.md](SECURITY.md).

Participation is governed by the [Code of Conduct](CODE_OF_CONDUCT.md).
