# 0001. One account only, identified by its numeric GitHub id

Status: Accepted

## Context

The server holds one person's profile. The only identity it must recognize is the owner. GitHub offers a
login name and a numeric account id. A login name can be renamed, and once released it can be claimed by
someone else; the numeric id never changes and is never reused.

## Decision

The server accepts exactly one GitHub account, configured as `PROFILE_OWNER_GITHUB_ID` (digits only; the
server refuses to start otherwise). The id is checked at three places: when the authorization code is
exchanged for a token, on every call that loads a token, and at the panel login. The login name is not
configured and not checked.

There is no user table, no sign-up and no second account.

## Consequences

- A renamed or recycled login can never lock the owner out or let a stranger in.
- Multi-user support would be a different product: it needs per-user storage, per-user sections and an
  admin story. It is out of scope on purpose.
- The owner must look up the numeric id once during setup (`gh api users/<login> --jq .id`).
