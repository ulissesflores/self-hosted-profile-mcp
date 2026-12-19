# Verifying what you run

You are about to put a server that guards personal data on the internet. Here is how to check that what you
run is what is published, using standard tools and no trust in this document.

| Layer | What it proves | How to check |
|---|---|---|
| Tests | The behaviour the README claims | `uv run pytest -q` |
| Checksums | The files of a checkout (and of a build) are byte-for-byte the recorded ones | `python3 scripts/make_checksums.py --verify SHA256SUMS`, or `sha256sum -c --ignore-missing SHA256SUMS` from the repository root |
| Build attestation | A release file was built by this repository's CI from a given commit | `gh attestation verify <file> --repo <owner>/<repo>` |
| Signed commits | The maintainer made them (tags will be signed too once a release exists) | `git log --show-signature` |
| License coverage | Every file states its license | `uvx --from "reuse[charset-normalizer]" reuse lint` |
| Repository hygiene | Pinned actions, minimal permissions, dependency updates | the [OpenSSF Scorecard](https://securityscorecards.dev/) of the repository |

## Checksums

[`scripts/make_checksums.py`](../scripts/make_checksums.py) writes a `SHA256SUMS` file that lists every tracked
file plus any wheel or source archive in `dist/`, in the format `sha256sum -c` understands. The CI uploads the
file as a build artifact next to the wheel and the source archive. To check a clone against it:

```bash
git checkout <tag>
python3 scripts/make_checksums.py --verify /path/to/SHA256SUMS      # prints "all files match"
```

A fresh checkout has no `dist/`; entries for build output are skipped until you run `uv build`.

## Build attestation

The CI builds the wheel and the source archive and records a signed provenance statement
([`actions/attest-build-provenance`](https://github.com/actions/attest-build-provenance)) that ties each file
to the workflow run and commit that produced it.

```bash
gh attestation verify dist/self_hosted_profile_mcp-<version>-py3-none-any.whl --repo <owner>/<repo>
```

## Signed commits (and tags, later)

Commits are signed with an SSH key. GitHub marks them "Verified" when the matching public key is registered as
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

There are no tags yet. When the first release is cut, its tag will be a signed annotated tag and
`git verify-tag <tag>` will check it the same way.

## Reproducible tests, pinned dependencies

`uv.lock` pins every dependency by hash, and FastMCP is pinned to an exact version because the consent filter
hooks into it ([ADR 0007](adr/0007-pinned-fastmcp-private-attributes.md)). `uv sync --frozen` installs exactly
what was tested.

## What this does not give you

There is no external timestamp of the release hashes and no third-party audit. If you need that for your own
use, hash the `SHA256SUMS` file and anchor it yourself (for example with OpenTimestamps).
