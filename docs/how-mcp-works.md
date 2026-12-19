# How MCP works

MCP is the part you need to understand to trust this server. It is smaller than it sounds.

> An interactive version of the login walk-through is in [`how-mcp-works.html`](how-mcp-works.html). Open it in
> a browser.

## Protocol, API, server, client: four words, four places

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/mcp-layers-dark.svg">
  <img alt="The four words: protocol, API, server, client" src="assets/mcp-layers-light.svg">
</picture>

| Word | What it is here |
|---|---|
| **Protocol** | MCP itself (Model Context Protocol): a written agreement on which messages exist, their JSON format and their order. Introduced by Anthropic in November 2024 as an open standard. Nobody installs a protocol; programs follow it. |
| **API** | The door of a service, each with its own rules. MCP is a standard way to describe and call such doors, so an AI can use any service without a custom integration. Every MCP server ends up being an API that follows the standard. |
| **Server** | The program that offers the tools. This repository is one: it keeps your profile and decides what each app may read. |
| **Client** | The AI app that calls the server (claude.ai, ChatGPT, Claude Code...). The model reads the tool list and decides by itself when to call each tool. |

Software is the server and the client. The protocol is the agreement between them. USB-C is a standard, not a
device: any charger that follows it fits any phone that follows it. A server written once works in every app
that speaks MCP.

## A whole MCP server in eight lines

This uses [FastMCP](https://gofastmcp.com), the library behind this project (pinned to the version in
`pyproject.toml`). It offers one tool, `add`. The text in triple quotes becomes the description the model reads
to know when to use the tool.

```python
from fastmcp import FastMCP

mcp = FastMCP("example")


@mcp.tool
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b
```

Run it with `mcp.run(transport="http", port=8000)`. The complete runnable file is
[`mcp-in-8-lines/tiny_server.py`](mcp-in-8-lines/tiny_server.py), and it is tested: the test suite calls `add`
with 2 and 3 and expects 5 (`tests/test_docs_example.py`). Try it yourself:

```bash
uv run python docs/mcp-in-8-lines/tiny_server.py --check
```

Expected output:

```text
['add']
5
```

Connected to an AI app, asking "what is 2 plus 3?" makes the model see the tool, call `add(a=2, b=3)`,
receive 5 and answer with it.

## Under the hood: three questions in JSON

Client and server exchange short messages over HTTPS. The format is [JSON-RPC](https://www.jsonrpc.org/):
each request has a `method`, and the answer comes back with the same `id`.

1. **`initialize`**: "hello, I speak MCP, this version". The server answers with its name and version.
2. **`tools/list`**: "what can you do?". The answer is the list of tools with their descriptions and fields.
3. **`tools/call`**: "run this tool with this data". The answer is the result as text.

What reading one section looks like on the wire (shortened):

```json
→ the app sends   POST /mcp   (token in the Authorization header)
{
  "jsonrpc": "2.0",
  "id": 7,
  "method": "tools/call",
  "params": {
    "name": "read_section",
    "arguments": { "name": "01-about-me" }
  }
}

← the server answers
{
  "jsonrpc": "2.0",
  "id": 7,
  "result": {
    "content": [
      { "type": "text", "text": "# 01 - About me\n\n| Fact | Value | ..." }
    ]
  }
}
```

## This server's tools

| Tool | What it returns |
|---|---|
| `list_sections` | Only the names of the sections released to the calling app |
| `read_section` | One section by name. If it was not released, the answer is the same as for a section that does not exist |
| `read_profile` | All released sections in one text, never a pre-built whole-profile file |
| `propose_fact` | Queues a fact for you to review; changes nothing by itself (can be switched off with `PROFILE_PROPOSALS=off`) |

Every tool first asks "which sections did this app receive?" and only then reads a file.

## The login is OAuth: the app never sees your password

OAuth is the same scheme as "Sign in with Google" on other sites. GitHub confirms who you are. The server
only receives "it is account number N" and hands the app a **token**, a temporary badge the app shows on each
call.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/login-flow-dark.svg">
  <img alt="Login walk-through: app, server, you, GitHub" src="assets/login-flow-light.svg">
</picture>

1. **You paste the address.** In the app, under connectors, you add `https://profile.example.com/mcp`.
2. **The app tries without a badge.** The server answers `401` ("login needed") and points to where the login
   is described (`/.well-known/oauth-protected-resource/mcp`).
3. **The server checks who is asking.** The app introduces itself and says where the badge must be returned.
   The server checks that return address against its closed list (see [ADR 0004](adr/0004-closed-redirect-list.md)).
4. **You sign in as the owner.** The server shows a page with the app's name and return domain and nothing
   about the profile. You follow "Sign in with GitHub" (`GET /panel?consent=...`); GitHub tells the server which
   account signed in, and only the owner's numeric id gets a session (`GET /auth/callback/panel`).
5. **You choose the sections.** Back on the consent screen, now with one checkbox per section, all unticked.
   You tick what this app may read (`GET /consent`, then `POST /consent`).
6. **GitHub sends you back with the code.** The app's own login at GitHub (often instant: GitHub skips its authorization screen for an app you already
   authorized) ends
   at `GET /auth/callback`, where the server receives the one-time code and hands it to the app.
7. **The server checks the account, then the app receives its badge.** The app exchanges the code for a token
   (`POST /token`). Here the server asks GitHub again which account signed in: if its numeric id is not the
   owner's, no token is issued. If it is, the grant is created now, not before.
8. **Every call goes through the filter.** Lists and reads carry the token; the server looks up the app's grant,
   returns only the ticked sections and logs the read (`POST /mcp`).

## Why this is safe to leave on the internet

The server has to be reachable, because the AI app calls it from the cloud. The protection is in the rules,
not in hiding the address:

1. **One GitHub account.** The server compares the account's fixed number, not its name. Any other account is
   refused ([ADR 0001](adr/0001-single-account-by-numeric-id.md)).
2. **Each app gets only what you ticked.** Nothing ticked, nothing read ([ADR 0002](adr/0002-consent-per-app-and-section.md)).
3. **Known return addresses only.** A look-alike site cannot receive the badge ([ADR 0004](adr/0004-closed-redirect-list.md)).
4. **Revoking is immediate.** The next call from that app fails.
5. **Sensitive data is not there.** It stays in a local MCP on your machine ([ADR 0006](adr/0006-sensitive-data-local-mcp-only.md)).
6. **HTTPS everywhere** between the app and the server.

## Connecting another app

In any app that accepts a "remote MCP connector" or "custom connector", paste the server address:

```text
https://profile.example.com/mcp
```

It opens the sign-in page, then the section screen, then the GitHub login for the app. If the app uses a return address the server does not
know, the login is refused and the attempt appears in your panel at `https://profile.example.com/panel`, where
you review the domain and release it. The panel has its own GitHub login and is not a connector address.
