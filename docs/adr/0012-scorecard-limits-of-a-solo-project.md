# 0012. Repository-hygiene checks that a one-person project cannot honestly pass

Status: Accepted

## Context

The OpenSSF Scorecard measures practices that assume a team. Some checks cannot be raised without pretending:
a second account that approves pull requests, a bypass that skips protection, or a placeholder organization.

## Decision

Everything that can be done honestly is done: a branch ruleset with required checks, no force pushes and signed
commits; hash-pinned dependencies and actions pinned by commit; least-privilege workflow tokens; CodeQL and
fuzzing in CI; a security policy with a private reporting link; signed release tags, and build attestations of the wheel and sdist.

These stay low, on purpose, and are not worked around:

| Check | Why it stays low |
|---|---|
| Code-Review | The only maintainer reviews their own pull requests; approving through a second account would be a pretense |
| Maintained | Counts activity over the last 90 days; a new repository scores 0 until it is old enough |
| Branch-Protection (above the solo ceiling) | The top tiers require a second human approver |
| Contributors | Scores distinct organizations among contributors; only a real one counts |
| Packaging | Not published to a package index: the server is run from a checkout (`uv sync --frozen`) |

## Consequences

- The aggregate Scorecard number is an observation, not a goal; the per-check table above is the acceptance.
- If a second maintainer joins, Code-Review and Branch-Protection are revisited.
