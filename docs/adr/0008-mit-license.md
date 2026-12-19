# 0008. MIT license

Status: Accepted

## Context

The project is a small, self-contained server meant to be copied, adapted and self-hosted by individuals. The
choice was between a permissive license (MIT, Apache-2.0) and a copyleft one (AGPL-3.0), which would require
anyone who runs a modified server over a network to publish their changes.

## Decision

MIT. It is the simplest permissive license, has no patent clause to evaluate, and fits a reference
implementation people will fork for personal use. A copyleft license would add friction for exactly the
audience this project is for, and the privacy guarantee does not depend on code secrecy.

## Consequences

- Anyone may use, modify and redistribute the code, including in closed products, without sharing changes.
- No explicit patent grant. If that matters to a contributor or user, Apache-2.0 would be the alternative to
  discuss in an issue.
