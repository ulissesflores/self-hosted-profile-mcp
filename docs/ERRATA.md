# Errata: *Consent Before Login*, report 2026-12, version 1.0.0

**English** · [Português (Brasil)](pt-BR/ERRATA.md)

Published on 2026-12-22. It applies to version 1.0.0 of the report in its four editions:
[English](https://doi.org/10.5281/zenodo.25531633), [Português (Brasil)](https://doi.org/10.5281/zenodo.25531637),
[Español](https://doi.org/10.5281/zenodo.25531639) and [Italiano](https://doi.org/10.5281/zenodo.25531642).

A critical reading made after publication, by an AI model with the whole repository at hand, found sentences that are
wrong or that say more than the evidence shows. Each point was then checked against the text, the code at the cited
commit (`bd9cce3`) and the primary sources. The published files stay as they are. A corrected version, 1.1.0, will
follow; until then, read version 1.0.0 with this page. Quotations are from the English edition; the other three make
the same statements.

## What still stands

The measured result does not change. Across the 20 synthetic profiles, without the owner gate an anonymous client
reads 153 of 153 section names and 459 of 459 description terms on the consent page; with the gate it reads 0 and 0,
and the masked page is the same for the 20 profiles. The threat counts of Table 2 are still what the published
matrix gives; item 6 says how far one of its labels can be trusted.

## Errors of fact

**1. The protocol does not cause the exposure** (Abstract; Sections 1, 2, 5, 6.2 and 7). The abstract says that the
MCP rule requires consent before the browser is forwarded, "so its consent page reaches someone not yet signed in".
That does not follow. The rule asks for consent before forwarding to the *third-party* authorization server; it does
not forbid the proxy from authenticating the owner first. The MCP security guidance asks for a registry of approved
clients "per user", checked before that forwarding, and [RFC 6749, section
3.1](https://www.rfc-editor.org/rfc/rfc6749.html#section-3.1), leaves the means of authentication open, naming
session cookies as an example. The server studied here shows that the two fit together: with the gate, the owner
signs in first, through a separate GitHub login; then comes the consent, and only then is the application's request
forwarded. The diagram in the guidance does draw the consent page before the user authenticates at the third party.
But the protocol does not require consent before the proxy authenticates the owner, and nothing in it asks for the
owner's data on that page.
*Read instead:* when an implementation draws a granular choice that lists the owner's own sections before it
authenticates the owner, the page reveals the owner's inventory. For the same reason the tension is not "latent in
any proxy server that lets the owner define the units of consent" (Section 5.1): a proxy that authenticates the
owner first does not have it.

**2. The tally of the first browser walk** (Section 6.4). "Of the six stages of that walk, three ran clean, two
passed only after a change of configuration and one failed." The record defines "clean" as the documented behaviour
under the default configuration, and stage 5 ran with the framework's guard switched off.
*Read instead:* two stages ran clean (1 and 2), three passed with a changed configuration (3, 4 and 5) and one
failed (6). Stages 3 and 4 needed the change; stage 5 ran under the one made for stage 4 and passed under the
default configuration in the second walk. The [record of the walk](browser-walk-2026-12-21.md) carries a dated note
on this; its original tally line was left as first published.

**3. How the numbers were checked** (Declarations). "Every number was checked against the repository by script and
test" is not true. Scripts and tests check the numbers listed in `data/paper_numbers.json`. The counts and
observations of the browser walks and the figures quoted from other studies are outside that check. Section 3.5
describes the scope correctly for the listed numbers and the walks.

## Statements that go beyond the evidence

**4. The general rule** (Abstract; Sections 1, 5.1 and 7). "What each principal sees depends only on that principal's
grant" is too strong, even for this server. The sign-in page varies with the requesting application, and an anonymous
`POST /register` is accepted or refused according to the return addresses the owner has allowed. Section 5.1 cites
Saltzer and Schroeder (1975) for the rule; their principle of complete mediation asks that every access be
checked for authority, which is not the same rule.
Nor does one server show that the rule can "apply anywhere" (Section 7).
*Read instead:* before sign-in, the page must not depend on owner data that the reader is not authorized to see.

**5. The cost of the gate** (Section 1). "We measure the render gate [...] together with its cost." The cost was not
measured. It is deduced from the design, as Section 4.3 says.

**6. Token passthrough, "covered"** (Section 6.1, Table 2). The tests refuse tokens signed with another key, but none
isolates a well-signed token issued for another audience: with the audience check of FastMCP disabled in memory, all 425
tests at the cited commit still pass. The check itself exists in the pinned FastMCP (`JWTIssuer.verify_token`), and
called directly it refused such a token. The missing test will come with version 1.1.0 of the software.

**7. State handles, "a test now pins the property it rests on"** (Section 6.1). The two tests pin the names of the
tools' arguments and look for a few words in the tools' descriptions. They do not follow a value from one tool's
result into another tool's argument: when we changed a copy so that `read_section` accepted the proposal name that
`propose_fact` returns, both still passed. The classification, out of scope, is supported by reading the code. The
missing test will come with version 1.1.0 of the software.

**8. Real names "would not change a count of zero"** (Section 6.3). In our trial this held for section names, which
carry a numeric prefix, and not for description terms. The instrument counts substrings, and ordinary words such as
"profile" or "sections" are already in the text of the sign-in page. With such words the count is above zero and
nothing has been disclosed.

**9. Other sentences that are too broad**

| Section | Sentence in version 1.0.0 | What the evidence supports |
|---|---|---|
| Abstract | the masked page body "is the same for every profile" | the same for all 20 profiles tested |
| 1 | "Granular consent was built to protect that list" | it limits what each application reads; in this server, what hides the names of ungranted sections in the tools is [ADR 0003](adr/0003-denied-section-looks-nonexistent.md) |
| 1 | "everything on it belongs to the requester" | the page may also name the server itself |
| 2.4 | "the very inventory that minimization was meant to protect" | the author's interpretation; the minimization rule quoted there does not say it |
| 4.1 | "an anonymous visitor cannot learn the names, the descriptions or how many sections exist" | not from this page; other routes were not examined for this |
| 4.2 | "unauthorized granting, which neither build allows" | in both builds an approval posted without an owner session is refused with HTTP 403; nothing wider was measured |
| 5.1 | ordinary scopes are "identical for every user" and per-section scopes "different for every owner" | general statements without a source; only this server's sections were studied |
| 5.2 | the framework's consent form, "whose protections the project inherits and tests" | the tests cover the refusal of a forged form, the framing headers and the project's own cookie; for the cookie that ties the framework's callback to the browser, the project relies on FastMCP |

## An omission

**10. Dynamic client registration is deprecated** (Section 1). The report calls the pattern "one common deployment" and
does not say that revision 2026-07-28 of MCP deprecates dynamic client registration, keeping it for backwards
compatibility. The guidance adds that the attack still applies to proxy servers that support it.

## Sources

- Model Context Protocol, revision 2026-07-28: [security considerations](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations),
  [security best practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices) and
  [authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization).
- Code at the cited commit: `src/profile_mcp/server.py` (`_owner_login_page`, `_show_consent_page`, `register_client`),
  `tests/test_consent.py`, `tests/test_provider.py`, `tests/test_redirect_flow.py`, `tests/test_no_state_handles.py`,
  `scripts/measure_surface.py`, `data/threat-matrix.json`.
