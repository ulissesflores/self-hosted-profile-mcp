# 0006. Sensitive data lives only in a local MCP

Status: Accepted

## Context

A server on the public internet is the wrong place for identity documents, health records or anything that
would be a disaster to leak. Consent filtering reduces who can read the hosted sections, but the data still
sits on a reachable machine.

## Decision

The hosted server only serves a closed list of Markdown sections you chose to host. Sensitive data goes
in a separate file read by a **local** MCP server over stdio (`profile_mcp.local`), which only apps on the
same machine can reach and which never opens a network socket. The file can be encrypted at rest through an
external decrypt command (SOPS, age, gpg, a password-manager CLI); the key stays on the owner's machine.

The hosted `propose_fact` tool also refuses text that looks like an ID number, card number or key, and points
to the local MCP instead.

## Consequences

- A full compromise of the hosted server cannot leak what it never had.
- Remote apps (a phone, a web chat) cannot reach the sensitive data; that is the point.
- The owner runs two things: the hosted server and, optionally, the local one.
