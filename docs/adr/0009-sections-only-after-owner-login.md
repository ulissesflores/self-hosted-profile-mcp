# 0009. Section names appear only after the owner signs in

Status: Accepted

## Context

The consent screen lists every section with its description. FastMCP sends the browser to that screen as soon
as an app starts a connection, before anyone has logged in at GitHub. Anyone who registers a client with an
accepted return address and opens `/authorize` could therefore read the names (and descriptions) of every
section without being the owner. [ADR 0003](0003-denied-section-looks-nonexistent.md) hides denied sections
from the tools, so showing them on a public screen contradicted its purpose.

## Decision

The section choice is drawn only for a browser that holds an **owner session**: the same signed, short-lived
session the panel uses, which exists only after a GitHub login confirmed the owner's numeric id.

- `GET /consent` without that session shows the app's declared name, its return domain and a "Sign in with
  GitHub" link. No section name, description or checkbox is in the page.
- The link goes to `/panel?consent=<transaction id>`. The transaction id must match a closed pattern and is
  carried in the signed state cookie; the page the login returns to is always built by the server (its own
  origin plus `/consent`), so the request cannot point it anywhere else. After a successful owner login the
  browser goes back to `/consent`, which now draws the checkboxes.
- The link only works as a click inside this server's own sign-in page: `/panel?consent=...` answers `403`,
  without a cookie and without any redirect, unless the browser says `Sec-Fetch-Site: same-origin`. A link on
  another site (the header is `cross-site`, `same-site` or `none`, or missing in an old browser) therefore
  cannot store the sign-in state or silently change which connection a sign-in belongs to. The plain `/panel`
  login is not affected.
- Both versions of `/consent` are sent with `Cache-Control: no-store` and `Vary: Cookie`, because the same URL
  answers differently depending on the cookie.
- Without a configured panel there is no owner login to offer, so `/consent` answers `503` and shows nothing.
- The panel must allow the same numeric account id as the server; the server refuses to start otherwise.
- `POST /consent` with "approve" and no owner session is refused with `403`, whatever it contains.
- If FastMCP's screen ever changes shape, the owner gets an error, never a page without the checkboxes.

The consent choice is still a pending entry bound to the browser that approved; it still becomes a grant only
at the code exchange, where the numeric id is checked again.

## Alternatives considered

- **Document the leak** and keep the old order. Cheap, but the section names stay public.
- **Move the GitHub login before the consent screen** inside FastMCP's own flow. It would mean overriding much
  more of the framework than ADR 0007 already accepts.

## Consequences

- An unauthenticated visitor learns nothing about the profile: not the names, not the descriptions, not how
  many sections exist.
- The owner signs in at GitHub twice per new connection: once to open the consent screen and once for the
  app's own login. GitHub usually skips its authorization screen for an OAuth App the account has already
  authorized, so the second round is often instant; with a separate OAuth App for the panel, or on first use,
  GitHub asks.
- Browsers without `Sec-Fetch-Site` cannot use this sign-in button (fail closed). Every current browser sends it.
- This does **not** stop someone from sending the owner a link to the consent screen of a connection the
  attacker started in their own account: the owner may well sign in and see that screen. The defence is the
  explicit screen, which names the app and its return domain; if you did not start the connection, deny it
  (see [SECURITY.md](../../SECURITY.md)). Nothing is granted without ticked sections and an approval.
- The sign-in page is a step, not a defence by itself: a link to `/panel?consent=<id>` signs the owner in
  silently when GitHub already trusts the app, as a link to `/consent?txn_id=<id>` did before; the same-origin
  rule above is what stops a foreign site from starting that login. What protects the profile is that nothing is drawn or granted without the owner's session, and that the numeric id is checked
  again at the code exchange.
- Only one owner sign-in to the panel can be pending per browser (one signed state cookie): starting a second one
  while the first is waiting at GitHub makes the first callback fail; start the connection again from the app. The
  app's own login, after the approval, is not limited this way: FastMCP keeps one cookie per transaction.
- The panel session (20 minutes) now also gates the consent screen. It does not grant any access to the
  profile by itself.
