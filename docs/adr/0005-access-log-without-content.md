# 0005. Access log records who read what, never the content

Status: Accepted

## Context

You want to know which app read which section and when. A log that copies the text would turn the
server's storage into a second, less protected copy of the profile.

## Decision

Each read records: time, app name, app key and section name. Nothing else. The log is capped at 1000 entries
(oldest dropped) and lives in the same encrypted storage as the grants. The panel shows the latest 50.

## Consequences

- The log answers "who read what" without ever holding the profile text.
- It is not an audit trail for compliance: it is bounded, and the app name is the one the client declared.
