# Architecture decision records

One short record per decision that shaped the design: context, decision, consequences. Format after
[Michael Nygard](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions).

| # | Decision | Status |
|---|---|---|
| [0001](0001-single-account-by-numeric-id.md) | One account only, identified by its numeric GitHub id | Accepted |
| [0002](0002-consent-per-app-and-section.md) | Consent per app and per section, not an address per level | Accepted |
| [0003](0003-denied-section-looks-nonexistent.md) | A denied section is indistinguishable from a missing one | Accepted |
| [0004](0004-closed-redirect-list.md) | Closed return-address list, released by the owner | Accepted |
| [0005](0005-access-log-without-content.md) | Access log records who read what, never the content | Accepted |
| [0006](0006-sensitive-data-local-mcp-only.md) | Sensitive data lives only in a local MCP | Accepted |
| [0007](0007-pinned-fastmcp-private-attributes.md) | Pin FastMCP and lock its private attributes with tests | Accepted |
| [0008](0008-mit-license.md) | MIT license | Accepted |
| [0009](0009-sections-only-after-owner-login.md) | Section names appear only after the owner signs in | Accepted |
| [0010](0010-seal-scope.md) | What the integrity seal covers, and what it leaves out | Accepted |
| [0011](0011-licenses-mit-code-cc-by-documents.md) | MIT for code, CC-BY-4.0 for documents and figures | Accepted |
| [0012](0012-scorecard-limits-of-a-solo-project.md) | Hygiene checks a one-person project cannot honestly pass | Accepted |
| [0013](0013-paper-numbers-and-declared-ablation.md) | Numbers come from scripts, and the "before" is a declared ablation | Accepted |
| [0014](0014-community-health-files-and-a-private-conduct-channel.md) | Community-health files and a private conduct channel | Accepted |
