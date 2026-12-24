# Browser walk-through, 2026-12-21

Two manual walks of the sign-in and consent chain in a real browser. They are observations, not part of the
test suite and not part of the seal: nothing here can be re-run from a clone (see
[What cannot be re-run](../REPRODUCIBILITY.md#what-cannot-be-re-run)). They are published because the first walk
found a defect that the passing test suite had not.

## Setup

| | Walk 1 | Walk 2 |
|---|---|---|
| Date | 2026-12-21 | 2026-12-21: first the cause on the old code, then the stages again after the fix |
| Commit | `ce3649403cd0e02fd53a6165c5985b6e1caded8d` | a working copy of the fix before it was merged (not published); the fix was merged as `b4cd29dcffdd6202dae6d3811923414281ca8e0b` |
| Browser | Chrome, default configuration (version not recorded) | the same |
| Server | clean clone, `http://localhost:8765`, the synthetic profile in `examples/profile` | the same |
| Owner sign-in | the real GitHub, through a throwaway OAuth App (callback on `localhost` only, scope `read:user`), deleted at the end | **simulated** on `localhost`; the real GitHub was not involved |
| MCP client | a client built on the official MCP Python SDK, with OAuth and no static token | the same |
| Server configuration | default, except where the table says otherwise | default throughout |

## Result by stage

"Clean" means the stage behaved as documented with the default configuration. Walk 1 ran all six stages; walk 2
repeated stages 4 to 6, the ones the fix touches.

| # | Stage | Walk 1 | Walk 2 |
|---|---|---|---|
| 1 | Discovery and client registration | clean: metadata 200; `POST /mcp` without a token 401; dynamic registration accepted | not repeated |
| 2 | The consent page (`/authorize` redirects to `/consent`) shows only the app name and return domain, no section and no profile data | clean | not repeated |
| 3 | Owner signs in | **deviation**: GitHub refused the panel's callback (`/auth/callback/panel`) until it was registered as a second address; with the app's exact matching (wildcard matching off), a path under the registered callback is not accepted | not repeated: this stage does not depend on this code |
| 4 | Owner ticks sections and approves | **deviation**: `POST /consent` answered 403 "Forbidden Origin"; completed only with the framework's host and origin protection switched off by an environment variable | clean: `POST /consent` carried `Origin: http://localhost:8765`, a token was issued |
| 5 | The app reads what was released and is refused the rest | clean: `list_sections` returned only the two ticked sections; the other three answered "unknown section", which does not reveal that they exist; the panel listed two reads and no content | clean: same result |
| 6 | Owner revokes in the panel, the next read is refused | **failure**: `POST /panel/revoke` answered 403 "Refused" (two attempts); the next read still worked, so access was not cut | clean: revocation accepted, the panel showed "No apps connected", the app's next call got 401 and was asked to authorize again |

Tally, walk 1: three stages clean (1, 2, 5), two with a deviation (3, 4), one failure (6). Walk 2: stages 4, 5 and 6
clean; stages 1 to 3 not repeated.

> **Note added on 2026-12-22 (row 6, walk 1).** The record above is left as first published. Row 6 does not say under
> which configuration the revocation was refused: the framework's host and origin protection was still switched off, by
> the environment variable row 4 mentions. The page showed "Refused", which is the answer of the panel's own check. With
> the protection on, the framework's guard answers first, with "Forbidden Origin", as it did for `POST /panel/logout` in
> the proof below. Row 5 of walk 1 belongs to the same run, and used the grant stage 4 obtained, so we now count it as a
> deviation. The tally of walk 1 is two stages clean (1, 2), three with a deviation (3, 4, 5) and one failure (6).
> This was inferred afterwards from the recorded answers and the code; the configuration of these two stages was not
> written down during the walk.

## Cause and fix

Both 403 answers have one cause. The consent and panel pages were served with `Referrer-Policy: no-referrer`.
Under that policy Chrome sends `Origin: null` (not an absent header) on a form POST to the page's own origin. The
framework's host and origin guard rejects `null`, and the panel's own check treats `null` as a foreign origin; the
panel's comment assumed a missing header, which is a different case.

Proof: before the fix, in the browser with the default configuration and the simulated sign-in, the guard received
`Origin: 'null'` on `POST /consent` and on `POST /panel/logout` and answered 403 "Forbidden Origin". The refusal on
`POST /panel/revoke` in walk 1 comes from the panel's own check, which has the same flaw and was fixed with the rest.

The fix serves both pages with `Referrer-Policy: same-origin`, so the form POST carries the server's own origin.
`null`, an origin of another site and `http` in place of `https` are still refused (on the panel by its own check, on
the consent form by the framework's guard, which `run()` switches on), and the CSRF token and the
`SameSite` cookie are unchanged. The cost: navigation inside the site sends the full referring address (including
the transaction id) again, but only to the same server, which already receives that address in the request line.

The test suite missed the defect for two reasons: every POST in it sent no `Origin` or a hand-written one, never one
derived from the headers of the page that holds the form; and `http_app()` alone leaves the guard off, so no test ran
with the guard that `run()` switches on. [`tests/test_browser_origin.py`](../tests/test_browser_origin.py) now
derives the origin from the page's own policy and runs with and without the guard. It failed 16 cases on the old code
(all by `Origin: null`) and passes on the new; making the panel accept `null` again fails 3 cases.

## What this record does not prove

- **The real GitHub in walk 2.** Acceptance of the return addresses, the "Authorize" screen, the code exchange,
  the `read:user` scope and the token check against GitHub's API were exercised only in walk 1, on the code before
  the fix. Walk 2 simulated the sign-in.
- **Any TLS or reverse-proxy deployment.** Both walks ran on `localhost:8765`, where the guard accepts loopback.
  A deployment behind a proxy was not walked.
- **Other browsers and versions.** One browser, one configuration, version not recorded. Behaviour of other
  browsers under `no-referrer` or `same-origin` is not measured here.
- **A repeatable result.** The walks were done once, by hand. The only automated trace is the test file named
  above, which models the browser's headers; it is not a browser.
- **Stage 3 after the fix.** It was not repeated, because the code does not touch it; the documentation was
  corrected instead ([self-hosting, step 1](self-hosting.md#1-create-the-github-oauth-app)).
