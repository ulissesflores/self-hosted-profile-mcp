# Verifying what you run

You are about to put a server that guards personal data on the internet. Here is how to check that what you
run is what is published, using standard tools and no trust in this document.

| Layer | What it proves | How to check |
|---|---|---|
| Tests | The behaviour the README claims | `uv run pytest -q` |
| Checksums | Every file listed in `REPO-SHA256SUMS` is byte-for-byte the recorded one in a checkout; a downloaded wheel and sdist match the digests in the `SHA256SUMS` file built with them | `python3 scripts/make_checksums.py --verify REPO-SHA256SUMS` from a checkout; `sha256sum -c --strict SHA256SUMS` in the folder with the downloaded wheel and sdist |
| Integrity seal | The code, tests, workflows and lock of a checkout hash to the published `chain_hash` ([ADR 0010](adr/0010-seal-scope.md)) | `python3 make_provenance.py --verify` |
| Paper numbers | Every number registered in `data/paper_numbers.json` matches its source: a value in a committed data file, or the live test count from `pytest --collect-only`; `--rerun` reruns the measurement scripts | `uv run python scripts/verify_paper_numbers.py --verify --rerun` (see [measurements](measurements.md)) |
| Build attestation | A wheel or sdist was built by this repository's CI from a given commit (recorded by every successful CI run on `main`) | `gh attestation verify <file> --repo <owner>/<repo> --source-digest <commit> --signer-workflow <owner>/<repo>/.github/workflows/ci.yml` ([how](#build-attestation)) |
| Signed commits and tags | The maintainer's SSH key signed them (GitHub's key, for the squash commits it creates on `main`) | `git log --show-signature`, `git verify-tag <tag>` ([for a release](#build-attestation)) |
| Archived release | Zenodo keeps a copy of each release; the concept DOI [10.5281/zenodo.25531596](https://doi.org/10.5281/zenodo.25531596) resolves to the latest version, and the record names the tag it archives | `curl -sL https://zenodo.org/api/records/25531596` (`metadata.version`, `metadata.related_identifiers`) |
| License coverage | Every file states its license | `uvx --from "reuse[charset-normalizer]" reuse lint` |
| Repository hygiene | Pinned actions, minimal permissions, dependency updates | the [OpenSSF Scorecard](https://securityscorecards.dev/) of the repository |

## Checksums

[`scripts/make_checksums.py`](../scripts/make_checksums.py) writes two files in the format `sha256sum -c`
understands. The CI uploads both as build artifacts next to the wheel and the source archive:

- `SHA256SUMS`: exactly two lines, the wheel and the source archive. In the folder where you downloaded them,
  `sha256sum -c --strict SHA256SUMS` must print `OK` twice and nothing else.
- `REPO-SHA256SUMS`: one line for every file tracked by git. To check a clone against it:

```bash
git checkout <commit>
python3 scripts/make_checksums.py --verify /path/to/REPO-SHA256SUMS      # prints "all files match"
```

## Build attestation

The CI builds the wheel and the source archive and records a signed provenance statement
([`actions/attest-build-provenance`](https://github.com/actions/attest-build-provenance)) that ties each file
to the workflow run and commit that produced it.

```bash
gh attestation verify dist/self_hosted_profile_mcp-<version>-py3-none-any.whl --repo <owner>/<repo>
```

Without more options the command accepts an attestation from any commit of the repository. Take the wheel, the
source archive and `SHA256SUMS` from the `dist` artifact of the successful CI run on the commit you mean to check,
and make the verification demand that commit (for a release, the commit of its signed tag). The first check
accepts the tag only if the maintainer's SSH key signed it: use an `allowed_signers` file that holds that one key
and nothing else, built as [Signed commits and tags](#signed-commits-and-tags) describes, so the principal
`repo-signer` names exactly that key; a tag signed by any other key stops the script:

```bash
set -e                                   # stop at the first check that fails
TAG="<tag>"                              # the release you check, e.g. v1.0.0
REPO="<owner>/<repo>"                    # the canonical repository, never a fork
git -c gpg.ssh.allowedSignersFile=./allowed_signers verify-tag "$TAG" > verify-tag.log 2>&1
grep 'Good "git" signature for repo-signer with' verify-tag.log   # the key listed as repo-signer
COMMIT=$(git rev-parse "$TAG^{commit}")
WHEEL=(dist/*.whl); SDIST=(dist/*.tar.gz)
if ! { [ ${#WHEEL[@]} -eq 1 ] && [ -f "${WHEEL[0]}" ] && [ ${#SDIST[@]} -eq 1 ] && [ -f "${SDIST[0]}" ]; }; then
  echo "expected exactly one wheel and one sdist in dist/"; exit 1
fi
for f in "${WHEEL[0]}" "${SDIST[0]}"; do
  gh attestation verify "$f" --repo "$REPO" --source-digest "$COMMIT" \
    --signer-workflow "$REPO/.github/workflows/ci.yml"
done
echo "both build files were attested by ci.yml from $COMMIT"
```

## Signed commits and tags

Commits the maintainer makes are signed with an SSH key. GitHub marks them "Verified" when the matching public key is registered as
a signing key on the maintainer's account, and lists those keys at
`https://api.github.com/users/<account>/ssh_signing_keys`. To check a clone on your own machine, put that
public key in an `allowed_signers` file under a neutral principal name:

```text
repo-signer ssh-ed25519 AAAA...   (the public signing key listed on the maintainer's GitHub account)
```

```bash
git config gpg.ssh.allowedSignersFile ./allowed_signers
git log --show-signature -1
```

Release tags are signed annotated tags, made with the same key; `git verify-tag <tag>` checks one the same way.

The squash commits on `main` that GitHub creates when it merges a pull request (committer `GitHub`) are signed
by GitHub with its own GPG key, not with the maintainer's key. GitHub marks them "Verified"; to check one locally,
import GitHub's public key (https://github.com/web-flow.gpg) with `gpg --import` and run
`git log --show-signature -1 <commit>`.

## Reproducible tests, pinned dependencies

`uv.lock` pins every dependency by hash, and FastMCP is pinned to an exact version because the consent filter
hooks into it ([ADR 0007](adr/0007-pinned-fastmcp-private-attributes.md)). `uv sync --frozen` installs exactly
what was tested.

## Manual browser walk-through

The sign-in and consent chain was also walked by hand in a real browser, before and after a fix. The record,
with each stage's result and what it does not prove, is [browser-walk-2026-12-21.md](browser-walk-2026-12-21.md).
It is an observation: the suite and the seal do not depend on it.

## What this does not give you

There is no external timestamp of the release hashes and no third-party audit. If you need that for your own
use, hash the `SHA256SUMS` file and anchor it yourself (for example with OpenTimestamps).
