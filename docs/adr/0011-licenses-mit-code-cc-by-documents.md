# 0011. MIT for code, CC-BY-4.0 for documents and figures

Status: Accepted

## Context

The repository was published under MIT ([ADR 0008](0008-mit-license.md)). A technical note about the design
(with figures and measured numbers) is now part of the release. Prose and figures are not software, and a
software license is a poor fit for them.

## Decision

Keep MIT for all code and for the existing documentation. Release the technical note, its figures and the
measured data tables (the `docs/paper/` folder) under CC-BY-4.0, declared per path in `REUSE.toml` so that
`reuse lint` keeps checking every file. The license text enters `LICENSES/` together with the first file that
uses it (REUSE reports an unused license as an error).

## Alternatives considered

- Switch the code to Apache-2.0 to match common practice in research software: it adds an explicit patent grant, but
  changing the license of a repository already public under MIT confuses people who cloned it, for little gain on
  a small server.
- MIT for everything, including the paper: attribution for prose would then rest on a clause written for
  software.

## Consequences

- Reusers of the code keep the MIT terms they already had.
- Quoting or translating the note needs attribution (CC-BY-4.0), not permission.
- Marks of the publishing laboratory are outside both licenses (see `NOTICE`).
