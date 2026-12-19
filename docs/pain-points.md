# The six pains, and the piece that solves each

You use more than one AI app. Each one asks the same questions, and each one either knows nothing about you
or, once you hand it a profile, knows everything. These are the six problems that come with that, and what
this server does about each. Every row points to the code and to the test that proves it.

| # | The pain | The piece that solves it | Proof |
|---|---|---|---|
| 1 | You repeat who you are to every AI | One profile served at one address; any MCP-capable app reads it | [`server.py`](../src/profile_mcp/server.py) `read_profile`, [`tests/test_server.py`](../tests/test_server.py) |
| 2 | Sharing is all or nothing | A consent screen per app with one checkbox per section | [`consent_ui.py`](../src/profile_mcp/consent_ui.py), [`tests/test_consent.py`](../tests/test_consent.py) |
| 3 | A third-party app sees what it should not | A filter on every call; no grant means no access; a denied section looks like a missing one | [ADR 0003](adr/0003-denied-section-looks-nonexistent.md), [`tests/test_filter.py`](../tests/test_filter.py) |
| 4 | There is no way to cut an app off | Revoke in the panel, effective on the next call | [`panel.py`](../src/profile_mcp/panel.py), [`tests/test_panel.py`](../tests/test_panel.py) |
| 5 | You do not know who read what | An access log (app, section, time) with no content | [ADR 0005](adr/0005-access-log-without-content.md), [`tests/test_grants.py`](../tests/test_grants.py) |
| 6 | Sensitive data ends up off your machine | A local MCP over stdio for it; it never goes in the hosted folder | [ADR 0006](adr/0006-sensitive-data-local-mcp-only.md), [`tests/test_local.py`](../tests/test_local.py) |

## 1. You repeat who you are to every AI

Each assistant starts from zero: your role, your stack, how you like answers, which time zone you live in.
You paste a paragraph into one chat, then into another, and the copies drift apart.

**What fixes it.** You keep the profile as a few Markdown files, one per section (`01-about-me.md`,
`05-preferences.md`, ...). The server publishes them through the Model Context Protocol at a single address.
Any app that speaks MCP can connect once and read the sections you allowed, today and next month, from the
same source. Edit a file and every connected app sees the change. See [How MCP works](how-mcp-works.md) for
the protocol and the [self-hosting guide](self-hosting.md) to run it.

## 2. Sharing is all or nothing

The usual options are "paste everything" or "paste nothing". There is no middle: you cannot tell one app
"you may know my work preferences, not my home network".

**What fixes it.** When an app connects, the server shows a consent screen with one checkbox per section,
all unticked, each with a one-line description and a sensitivity label. You tick what that app may read.
Ticking nothing means the app does not connect. The choice belongs to that app only; another app has its own.

## 3. A third-party app sees what it should not

Even with a middle ground, a mistake in the app, a compromised app or a manipulated model could ask for more
than you gave it.

**What fixes it.** The permission is not a request header the app can edit. It is a grant stored on the
server and read on every call. `list_sections` returns only what the app holds. `read_section` for anything
else answers `unknown section; use list_sections`, the same sentence as for a section that does not exist, so
the app cannot learn which names are withheld. The consent screen that lists the sections is drawn only after the
owner signed in at GitHub; before that, whoever starts a login sees the app's name and return domain and nothing
else ([ADR 0009](adr/0009-sections-only-after-owner-login.md)). Whole-profile reads are assembled from granted sections
only.

## 4. There is no way to cut an app off

Once you pasted your profile somewhere, it stays there. Even with a connector, many setups give you only the
nuclear option: delete the connection and start over.

**What fixes it.** The owner's panel lists every connected app, what it can read and when it last read. You
can change its sections or press **Revoke**. Revoking deletes the grant and ends the app's tokens; the next
call from that app is refused. No waiting for a token to expire.

## 5. You do not know who read what

When several apps can read your profile, "has anything read my work section this week?" should have an
answer.

**What fixes it.** Every read is recorded with the app name, the section name and the time, and shown in the
panel. The record never contains the text that was read, so the log is not a second copy of your profile.

## 6. Sensitive data ends up off your machine

Identity numbers, health records and similar data should not live on a public server at all, however well
filtered.

**What fixes it.** The hosted server serves only the closed list of sections you put in its folder, and its
`propose_fact` tool rejects text that looks like an ID number, a card number or a key. Sensitive data lives
in a separate file that a **local** MCP server reads over stdio: only apps on your own machine can reach it,
it opens no network port, and the file can stay encrypted with a key that never leaves your computer.

## What this does not solve

Honest limits, so you can decide with the facts:

- **An app that was granted a section can keep what it read.** The server controls access, not what an app
  or its model provider does with text after reading it. Grant sections you would be comfortable having
  copied.
- **The consent unit is the app plus the host it returns to.** Two apps with the same client id served from the same host share one grant.
- **One person, one profile.** There are no multiple users, groups or roles.
- **You are the operator.** The server, its OAuth App and its secrets are yours to run and patch; see
  [SECURITY.md](../SECURITY.md).
