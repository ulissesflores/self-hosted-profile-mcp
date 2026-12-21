# Security policy

This project is a door to personal data that you leave open on the internet. Please read this before you run
it, and report problems privately.

## Reporting a vulnerability

Report it privately at <https://github.com/ulissesflores/self-hosted-profile-mcp/security/advisories/new>
(GitHub private vulnerability reporting). Do not open a public issue for a security problem. Include what you
found, how to reproduce it and the version.

Timeline: an acknowledgement within 7 days, a fix or a documented decision within 90 days, and coordinated
public disclosure only after a fix is released (or after 90 days, whichever comes first). Reports are handled
by the maintainer on a best-effort basis; there is no bug bounty.

Only the latest release is supported.

## What the server defends against

| Threat | Defence |
|---|---|
| Another GitHub account logs in | The numeric account id is checked at code exchange, on every token load and at the panel login |
| An app reads sections it was not given | Grant looked up on every call; default deny; a denied section looks like a missing one |
| A look-alike site steals the authorization code | Closed return-address list, strict validation, release only by the owner |
| A forged consent or panel action (CSRF) | Per-session CSRF token, same-origin check, `__Host-` cookies (HttpOnly, Secure, Lax) |
| A foreign site silently swapping the consent the owner is about to give | The login link that carries a transaction needs `Sec-Fetch-Site: same-origin` (absent = refused), so it only starts from this server's own page and cannot change which connection a login belongs to ([ADR 0009](docs/adr/0009-sections-only-after-owner-login.md)) |
| Section names read by someone who is not the owner | The consent screen is drawn only after the owner's GitHub login ([ADR 0009](docs/adr/0009-sections-only-after-owner-login.md)); before it, only the app name and return domain appear |
| A consent choice hijacked between screens | The pending choice is bound to a secret that only the consenting browser holds |
| Script injection through app names or text | Everything is HTML-escaped; control and bidi characters are stripped from proposals, redirect attempts and app names; CSP `default-src 'none'`, no JavaScript |
| Prompt injection through proposed facts | Third-party text is stored in a fenced block, queued as a new file, never merged automatically |
| A secret pasted into a proposal | Proposals that look like ID numbers, card numbers or keys are refused |
| Directory traversal or symlink tricks | Sections come from a closed regex list; symlinks and files outside the folder are ignored |
| Flooding | nginx rate limits, request size caps, bounded stores (attempts, released addresses, access log) |

## What it does not defend against

- **A compromised host.** Anyone with root on the server can read the profile files, the environment file and
  the state. Keep the host patched and its SSH locked down.
- **A leaked environment file.** It holds the OAuth client secret and the signing key. Rotate both if it leaks.
- **A connection you did not start.** Anyone can add this server as a connector in their own account and send
  you a link to its consent screen. The server cannot tell that from a connection you started yourself: the
  explicit screen, which names the app and its return domain, is the defence. If you did not start the
  connection, deny it (or close the page); nothing is granted until you tick sections and approve.
- **An app that copies what it was allowed to read.** Grant only what you accept being copied.
- **Changes in the framework it builds on.** FastMCP is pinned; a version bump can silently change a hook the
  filter relies on. The tests are the safety net: run them before bumping.

## Operating it safely

- Run it as the unprivileged user from [`deploy/profile-mcp.service`](deploy/profile-mcp.service) with its
  hardening options, behind HTTPS.
- Keep the environment file at mode `0640`, owned by root and the service group. Never commit it.
- Keep the profile folder free of secrets: only the sections you want to host.
- Put sensitive data in the local MCP, not in the hosted profile ([ADR 0006](docs/adr/0006-sensitive-data-local-mcp-only.md)).
- Review **Apps waiting for approval** in the panel before releasing an address, and look at the domain, not
  the declared name.
- Revoke apps you no longer use. In an emergency, stop the service or delete the OAuth App.
