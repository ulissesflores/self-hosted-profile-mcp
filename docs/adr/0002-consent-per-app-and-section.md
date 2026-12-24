# 0002. Consent per app and per section, not an address per level

Status: Accepted

## Context

Different AI apps deserve different views of the same profile. Two designs were considered:

1. **One server address per sensitivity level** (for example `/mcp/public`, `/mcp/private`): the owner
   connects each app to the address matching how much they trust it.
2. **One address, a consent screen per app** where the owner ticks the sections that app may read.

The first design was rejected as fragile: the secret is the path, so a pasted URL or a log line is enough
to widen access; levels are a coarse, shared vocabulary that never fits one section's sensitivity; changing
what an app sees means reconnecting it; and there is nothing to revoke except the address itself.

OAuth scopes were also considered as the carrier of the choice. They do not work here: the upstream
identity provider (GitHub) returns only its own scopes, so custom scopes disappear when the authorization
code is exchanged.

## Decision

A single `/mcp` address. When an app connects and the owner has signed in ([0009](0009-sections-only-after-owner-login.md)),
the server shows a consent screen with one checkbox per
section, all unticked, with a one-line description and a sensitivity label. Ticking nothing means the app
does not connect.

The choice is stored as a **grant** in the server's own encrypted storage, keyed by the app's client id plus
the host it returns to. A grant is not carried inside the token: it is looked up on every call, so changing
or revoking it takes effect on the very next request. Every tool filters by the grant. A different return
host is a different app and asks for consent again.

## Consequences

- The owner decides per app and per section, and can change it later in the panel without reconnecting.
- The server depends on a few private attributes of its OAuth framework to bind a token to a grant (see
  [0007](0007-pinned-fastmcp-private-attributes.md)).
- One lookup per call. The storage is local, so the cost is small.
- Apps that share a return host still hold separate grants, because the client id is part of the key.
