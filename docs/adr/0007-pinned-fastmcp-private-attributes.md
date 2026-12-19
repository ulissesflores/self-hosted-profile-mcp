# 0007. Pin FastMCP and lock its private attributes with tests

Status: Accepted

## Context

Binding a consent choice to the right token requires hooking the OAuth proxy of the FastMCP framework at
points it does not expose publicly: the consent page rendering and submission, the transaction and code
stores, the token validator and the grant-ending routine.

## Decision

Use those hooks, but contain the risk: the framework version is pinned exactly (`fastmcp==4.2.9`), the
overridden methods are listed in the provider's docstring, and the test suite exercises the whole flow
(consent, login, code exchange, token load, revocation) so that any change in the framework's shape fails the
tests instead of silently weakening the filter. The consent screen **fails closed**: if the page no longer
has the expected marker, it returns an error instead of a page without the checkboxes.

## Consequences

- Upgrading FastMCP is a deliberate act: bump the pin, run the tests, read the failures.
- Dependabot is configured to ignore FastMCP, so no automatic bump PR arrives: re-check the hooks by hand when you upgrade.
