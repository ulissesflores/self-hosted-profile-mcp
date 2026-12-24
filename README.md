<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/banner-en-dark.svg">
  <img alt="self-hosted-profile-mcp: your profile, served to your AI apps. Only the sections you tick." src="assets/brand/banner-en-light.svg" width="100%">
</picture>

**Tell every AI who you are once. Decide, app by app and section by section, what each one may read.**

**English** · [Português (Brasil)](README.pt-BR.md) · [Español](README.es.md) · [Italiano](README.it.md) · [עברית](README.he.md)

[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25531596-0f766e)](https://doi.org/10.5281/zenodo.25531596)
![License: MIT](https://img.shields.io/badge/license-MIT-0f766e)
![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-0f766e)
![tests: 432](https://img.shields.io/badge/tests-432-0f766e)
![MCP server](https://img.shields.io/badge/MCP-server-0f766e)
![FastMCP 4.2.9](https://img.shields.io/badge/FastMCP-4.2.9-0f766e)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/18493/badge)](https://www.bestpractices.dev/projects/18493)

</div>

> [!IMPORTANT]
> **What it is.** A small server you run yourself. It publishes your personal profile (one Markdown file per
> section) to AI apps over the [Model Context Protocol](docs/how-mcp-works.md). You sign in with one GitHub
> account, and when an app connects you see a screen with one checkbox per section, **all unticked**. The app
> reads only what you tick. You can change that or cut the app off at any time, and every read is logged
> without its content.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/cards-en-dark.svg">
  <img alt="0 sections ticked by default; 4 tools, each filtered by the app's grant; 4 built-in return addresses; 432 tests" src="assets/brand/cards-en-light.svg" width="100%">
</picture>

## Why this exists: six pains, and the piece that solves each

| The pain | What fixes it |
|---|---|
| You repeat who you are to every AI | One profile, one address; any MCP app reads it |
| Sharing is all or nothing | A consent screen per app with one checkbox per section |
| A third-party app sees what it should not | A grant checked on every call; a denied section looks like a missing one |
| There is no way to cut an app off | Revoke in the panel; the next call fails |
| You do not know who read what | An access log: app, section, time, never the content |
| Sensitive data ends up off your machine | A local MCP for it; it never goes in the hosted folder |

Each row has a longer explanation, the code and the test that proves it in [docs/pain-points.md](docs/pain-points.md).

## See it work

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/demo/consent-filter-dark.gif">
  <img alt="Terminal recording: two apps with different grants list and read different sections; a denied section answers 'unknown section'; the access log shows names only" src="assets/demo/consent-filter-light.gif" width="760">
</picture>
</p>

Two apps, one profile. The note-taking app was granted two sections; the coding agent was granted three. A
section an app was not given answers exactly like a section that does not exist.

## Quick start (no server needed)

```bash
git clone https://github.com/ulissesflores/self-hosted-profile-mcp.git self-hosted-profile-mcp && cd self-hosted-profile-mcp
uv sync
uv run pytest -q          # 432 passed
uv run python examples/demo.py
```

The demo above is that last command. To run the real thing on your own domain, follow the
[self-hosting guide](docs/self-hosting.md): GitHub OAuth App, environment file, systemd, nginx, first login,
connecting claude.ai, ChatGPT or Claude Code.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/login-flow-dark.svg">
  <img alt="Login walk-through between you, the AI app, this server and GitHub, in eight steps" src="docs/assets/login-flow-light.svg" width="100%">
</picture>

If MCP is new to you, start with [How MCP works](docs/how-mcp-works.md) (also as an
[interactive page](docs/how-mcp-works.html)): protocol vs API vs server vs client, an eight-line server you can
run, the JSON messages, and the login above step by step. The design is in
[docs/architecture.md](docs/architecture.md) and every decision has a record in [docs/adr](docs/adr/README.md).

## At a glance

| | |
|---|---|
| Tools | `list_sections`, `read_section`, `read_profile`, `propose_fact` (switchable off) |
| Login | GitHub OAuth, restricted to **one account by numeric id** |
| Consent | Per app and per section, default deny, changeable later |
| Return addresses | Closed list (claude.ai, ChatGPT, loopback); the owner releases others in the panel |
| Panel | Apps, sections, revoke, released addresses, access log; own login, CSRF, strict CSP |
| Sensitive data | Local MCP over stdio, optional external decrypt command |
| Stack | Python 3.13, [FastMCP](https://gofastmcp.com) pinned to 4.2.9, no database |
| Configuration | `PROFILE_*` environment variables ([list](docs/self-hosting.md#4-configure-the-environment)) |

## What is and is not claimed

| Claimed (and tested) | Not claimed |
|---|---|
| Only the configured GitHub account can get a token or open the panel | That an app which was granted a section cannot copy what it read |
| An app reads only the sections ticked for it, on every call | Protection against a compromised server host or a leaked environment file |
| Revoking or editing a grant applies on the next call | Multiple users, groups or roles: one person, one profile |
| The access log never stores content | A tamper-proof audit trail: the log is bounded and the app name is self-declared |
| Return addresses outside the closed list are refused until released | That the framework this depends on will not change: it is pinned and its hooks are locked by tests ([ADR 0007](docs/adr/0007-pinned-fastmcp-private-attributes.md)) |

How the project's own tests stand against the eleven threats of the MCP security guide, in the maintainer's reading ([data](data/threat-matrix.json)):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/figures/threats-en-dark.svg">
  <img alt="The eleven threats of the MCP security guide against this project: status of each and number of tests cited" src="assets/figures/threats-en-light.svg" width="100%">
</picture>

## Integrity

Releases and builds are meant to be checkable by anyone: see [docs/verifying.md](docs/verifying.md) for the
checksums file, signed commits, build attestations and the REUSE license check. The maintainer's commits and release
tags are signed with an SSH key; the squash commits GitHub creates when it merges a pull request carry GitHub's
own signature. Each release is archived on Zenodo under the concept DOI
[10.5281/zenodo.25531596](https://doi.org/10.5281/zenodo.25531596), which resolves to the latest version.

```bash
uv run pytest -q                 # the suite, including the privacy and brand-number guards
uvx --from "reuse[charset-normalizer]" reuse lint   # every file carries a license
```

## Repository layout

```text
src/profile_mcp/      the server (core, grants, redirects, panel, consent screen, local MCP)
tests/                432 tests, including the ones that pin FastMCP's hooks and the doc examples
docs/                 pain points, how MCP works, architecture, self-hosting, verifying, adr/
deploy/               systemd unit, nginx snippets, environment file template
examples/             a generic example profile, descriptions, a local sensitive file, an offline demo
assets/               banner, finding cards and demo recordings (generated by code)
```

## The report

This repository is the replication package of Codex Hash Research Report 2026-12, *Consent Before Login:
When Granular Consent Shows Strangers the List It Was Built to Guard. An Ablation on a Personal MCP Server*,
published in four editions, each with its own DOI:

| Edition | DOI | File |
|---|---|---|
| **English** | [10.5281/zenodo.25531632](https://doi.org/10.5281/zenodo.25531632) | [PDF](docs/paper/paper-final-en.pdf) · [DOCX](docs/paper/paper-final-en.docx) |
| Português (Brasil) | [10.5281/zenodo.25531636](https://doi.org/10.5281/zenodo.25531636) | [PDF](docs/paper/paper-final.pdf) · [DOCX](docs/paper/paper-final.docx) |
| Español | [10.5281/zenodo.25531638](https://doi.org/10.5281/zenodo.25531638) | [PDF](docs/paper/paper-final-es.pdf) · [DOCX](docs/paper/paper-final-es.docx) |
| Italiano | [10.5281/zenodo.25531641](https://doi.org/10.5281/zenodo.25531641) | [PDF](docs/paper/paper-final-it.pdf) · [DOCX](docs/paper/paper-final-it.docx) |

## How to cite

Cite the software from [CITATION.cff](CITATION.cff); GitHub's "Cite this repository" button reads the same file.

```bibtex
@software{self_hosted_profile_mcp,
  author  = {Flores, Carlos Ulisses},
  title   = {self-hosted-profile-mcp: a personal MCP server with per-application, per-section consent},
  version = {1.1.0},
  year    = {2026},
  doi     = {10.5281/zenodo.25531596},
  url     = {https://github.com/ulissesflores/self-hosted-profile-mcp}
}
```

## How to contribute

Start with the contributing guide ([English](CONTRIBUTING.md) · [Português (Brasil)](docs/community/CONTRIBUTING.pt-BR.md) · [Español](docs/community/CONTRIBUTING.es.md) · [Italiano](docs/community/CONTRIBUTING.it.md) · [עברית](docs/community/CONTRIBUTING.he.md)): set up, tests first, the guarantees a change must keep, and the
checks a pull request runs. Issue reports use the forms in `.github/ISSUE_TEMPLATE/`, and pull requests the template in `.github/`. Participation follows the
Code of Conduct ([English](CODE_OF_CONDUCT.md) · [Português (Brasil)](docs/community/CODE_OF_CONDUCT.pt-BR.md) · [Español](docs/community/CODE_OF_CONDUCT.es.md) · [Italiano](docs/community/CODE_OF_CONDUCT.it.md) · [עברית](docs/community/CODE_OF_CONDUCT.he.md)). Report vulnerabilities privately, as [SECURITY.md](SECURITY.md) explains.

## License

[MIT](LICENSE) ([why](docs/adr/0008-mit-license.md)), except the code of conduct, which is the Contributor Covenant
text, and the report in `docs/paper/`, both under [CC BY 4.0](LICENSES/CC-BY-4.0.txt) (see [NOTICE](NOTICE)).

---

**Author:** [Ulisses Flores](https://ulissesflores.com) · [page of the report on the site](https://ulissesflores.com/en/research/consent-before-login)

<sub>Correction note: version 1.1.0 of the report replaces version 1.0.0. The cause of the exposure is the implementation, not the protocol, and one threat went from covered to partial. The measured results of Section 4 did not change. What changed ([English](docs/report-changes-1.1.0.md) · [Português (Brasil)](docs/pt-BR/report-changes-1.1.0.md)).</sub>
