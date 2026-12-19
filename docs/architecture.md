# Architecture

## Components

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/architecture-dark.svg">
  <img alt="Architecture: apps, server, GitHub, profile folder, local MCP" src="assets/architecture-light.svg">
</picture>

| Piece | Module | What it does |
|---|---|---|
| Section store | [`core.py`](../src/profile_mcp/core.py) | Lists and reads `NN-name.md` files from one folder, read-only, closed list by regex, no symlinks; queues proposed facts as new files |
| OAuth provider | [`server.py`](../src/profile_mcp/server.py) | A subclass of FastMCP's GitHub provider: one account by numeric id, consent screen with checkboxes, binds each token to a grant |
| Grants | [`grants.py`](../src/profile_mcp/grants.py) | Per-app grants, pending choices, token bindings and the content-free access log, in FastMCP's encrypted storage |
| Return addresses | [`redirects.py`](../src/profile_mcp/redirects.py) | Validation of return addresses, the owner's released list, blocked attempts |
| Panel | [`panel.py`](../src/profile_mcp/panel.py) | Owner's web panel: own GitHub login, signed session cookie, CSRF, revoke, edit sections, release addresses |
| Descriptions | [`descriptions.py`](../src/profile_mcp/descriptions.py) | Optional one-line text and sensitivity per section, from a JSON file you control |
| Local MCP | [`local.py`](../src/profile_mcp/local.py) | stdio server for a sensitive local file, optional external decrypt command |

## Request path

1. The app sends `POST /mcp` with a bearer token.
2. FastMCP validates the token; `load_access_token` confirms the GitHub account id is the owner's, finds the
   grant bound to this token, drops sections that no longer exist, and puts `sections`, `app` and `app_key`
   into the token claims. No grant, or no section left, means no access (401).
3. Every tool reads those claims and filters. The result of `read_section`/`read_profile` is returned and the
   read is logged by section name.

## Where state lives

All state is in FastMCP's client storage (encrypted at rest, a directory under `FASTMCP_HOME`):

| Collection | Contents |
|---|---|
| `profile-grants` | grants (app, sections, times, bound token ids) and the access log |
| `profile-binds` | token id -> grant key |
| `profile-pending` | consent choices waiting for the login to finish (15 min) |
| `profile-redirects` | addresses the owner released, blocked attempts (7 days) |

The profile text is never copied there. Proposals are plain files in `PROFILE_PROPOSALS_DIR`.

## Trust boundaries

| Boundary | Control |
|---|---|
| Internet -> server | HTTPS at the reverse proxy, rate limits, exact route list, request size caps |
| App -> data | Owner login, then per-app grant, default deny |
| Browser -> panel | Separate login, `__Host-` cookie, HttpOnly/Secure/Lax, CSRF token, same-origin check, strict CSP |
| Server -> secrets | Environment file readable by the service user only; the service runs with systemd hardening |
| Server -> sensitive data | None: it is never given any (see [ADR 0006](adr/0006-sensitive-data-local-mcp-only.md)) |
