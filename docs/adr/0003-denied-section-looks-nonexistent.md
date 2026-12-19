# 0003. A denied section is indistinguishable from a missing one

Status: Accepted

## Context

If reading a section the app was not given returned "access denied", the app (or a prompt-injected model)
could enumerate the section names that exist, and could learn that a section is withheld, which is itself
information.

## Decision

`read_section` and `propose_fact` answer a not-granted section with the same error as a section that does not
exist: `unknown section; use list_sections`. `list_sections` returns only granted names. `read_profile`
assembles its text from granted sections only and never serves a pre-built whole-profile file.

## Consequences

- An app cannot probe for names it was not given **through the tools**.
- The consent screen, which lists every section, is drawn only after the owner signs in
  ([0009](0009-sections-only-after-owner-login.md)); before that an app or a visitor sees no section name.
- Debugging is a little harder for the owner: "unknown section" can mean "denied". The panel shows exactly
  what each app was granted, which is where to look.
