# 0004. Closed return-address list, released by the owner

Status: Accepted

## Context

In OAuth, the authorization code is sent to the app's return address (redirect URI). If a server accepts any
address a client registers, a malicious page can register its own address, trick the owner into approving,
and receive the code. Dynamic client registration makes this easy to attempt.

## Decision

The server accepts only a short built-in list (claude.ai, ChatGPT, and loopback addresses for local clients).
Any other address is refused at registration. A refused attempt is recorded (address, declared name, time; no
token, no content; capped, deduplicated, kept 7 days) and shown in the panel under "Apps waiting for
approval". The owner can review the domain and release the address. Releases only ever add to the built-in
list, never replace it. Validation rejects wildcards, fragments, user-info, non-HTTPS for non-loopback hosts,
IP literals and path traversal.

Releasing an address grants nothing by itself: the app still goes through consent and the owner's login.

## Consequences

- A new app needs one extra click the first time, and the owner sees the real domain first.
- The declared app name is shown as "declared, not verified"; the domain is what to trust.
- Removing a released address stops new connections; already connected apps keep working until revoked.
