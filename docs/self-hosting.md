# Self-hosting guide

From an empty Linux server to your profile connected in an AI app. Commands are copy-and-paste; replace
`profile.example.com` with your own domain. Every command below was written against the files in this
repository; the checks tell you what you should see.

> [!IMPORTANT]
> This server is a door onto personal data that you leave open on the internet. Read
> [SECURITY.md](../SECURITY.md) once before you start, and keep the server patched.

## 0. What you need

| Need | Why |
|---|---|
| A Linux server with systemd (Ubuntu or Debian is assumed below) | Runs the service |
| A domain name pointing to it, with HTTPS (a certificate for `profile.example.com`) | AI apps only talk to HTTPS servers |
| nginx (or another reverse proxy) | TLS, rate limits, exact routes |
| [uv](https://docs.astral.sh/uv/) | Installs Python 3.13 and the pinned dependencies |
| A GitHub account | The one that will be allowed in |
| About 150 MB RAM | The service is capped at 300 MB in the unit file |

## 1. Create the GitHub OAuth App

1. GitHub -> Settings -> Developer settings -> OAuth Apps -> **New OAuth App**.
2. Application name: anything (for example `My profile MCP`). Homepage URL: `https://profile.example.com`.
3. Authorization callback URL: `https://profile.example.com/auth/callback`.
4. Register the panel's callback too: **Add redirect URI** and enter `https://profile.example.com/auth/callback/panel`.
   Both addresses must be listed, exactly as written (leave wildcard matching off). GitHub compares the return
   address exactly: a path under the registered callback is not accepted, and the panel login fails with
   "The redirect_uri is not associated with this application". (If you prefer to keep the panel on a separate app,
   create one with only the panel callback and set `PROFILE_PANEL_GITHUB_CLIENT_ID` and
   `PROFILE_PANEL_GITHUB_CLIENT_SECRET` in step 4.)
5. Generate a client secret and keep it for step 4.

## 2. Find the numeric id of your GitHub account

The server allows one account, identified by its numeric id (names can be renamed and reused; ids cannot).

```bash
gh api users/YOUR-LOGIN --jq .id
# or, without the GitHub CLI:
curl -s https://api.github.com/users/YOUR-LOGIN | grep '"id"'
```

Example output: `123456789`. This is `PROFILE_OWNER_GITHUB_ID`.

## 3. Install the service

```bash
# A user with no shell and no home
sudo useradd --system --home-dir /var/lib/profile-mcp --shell /usr/sbin/nologin profile-mcp

# The code (read-only for the service) and its dependencies. The server needs Python 3.13, which Ubuntu 24.04
# and Debian 12 do not ship, so let uv download one into a folder the service user can read (NOT root's home).
sudo git clone https://github.com/YOUR-ACCOUNT/self-hosted-profile-mcp.git /opt/profile-mcp    # your fork or clone URL
cd /opt/profile-mcp && sudo env UV_PYTHON_INSTALL_DIR=/opt/uv-python "$(command -v uv)" sync --frozen --no-dev
sudo chmod -R a+rX /opt/uv-python /opt/profile-mcp
sudo -u profile-mcp /opt/profile-mcp/.venv/bin/python -V     # must print Python 3.13.x, not "permission denied"

# Your profile: one Markdown file per section, named NN-name.md
sudo mkdir -p /srv/profile-mcp/profile
sudo cp /opt/profile-mcp/examples/profile/*.md /srv/profile-mcp/profile/    # then edit them
sudo chown -R root:profile-mcp /srv/profile-mcp && sudo chmod -R u=rwX,g=rX,o= /srv/profile-mcp
```

A section is any file named with two digits, a dash and a lowercase name (`01-about-me.md`,
`12-travel.md`). Anything else in the folder is never listed or served: keep keys, drafts and notes out of
it anyway.

Optional: one line of description and a sensitivity label per section, shown on the consent screen and in the
panel. Copy and edit [`examples/descriptions.json`](../examples/descriptions.json):

```bash
sudo cp /opt/profile-mcp/examples/descriptions.json /srv/profile-mcp/descriptions.json
```

## 4. Configure the environment

```bash
sudo mkdir -p /etc/profile-mcp
sudo cp /opt/profile-mcp/deploy/profile-mcp.env.example /etc/profile-mcp/env
sudo chown root:profile-mcp /etc/profile-mcp/env && sudo chmod 0640 /etc/profile-mcp/env
sudo nano /etc/profile-mcp/env      # fill in every value
```

| Variable | Meaning |
|---|---|
| `PROFILE_GITHUB_CLIENT_ID`, `PROFILE_GITHUB_CLIENT_SECRET` | From the OAuth App (step 1) |
| `PROFILE_JWT_SIGNING_KEY` | At least 32 random bytes, different from the client secret: `openssl rand -base64 48` |
| `PROFILE_BASE_URL` | `https://profile.example.com` (no trailing slash) |
| `PROFILE_OWNER_GITHUB_ID` | The number from step 2 |
| `PROFILE_DESCRIPTIONS_FILE` | Optional: path of the descriptions JSON (add `Environment=` or set it in the env file) |
| `PROFILE_PROPOSALS` | `off` removes the `propose_fact` tool |
| `PROFILE_PANEL_GITHUB_CLIENT_ID`, `PROFILE_PANEL_GITHUB_CLIENT_SECRET` | Optional second OAuth App for the panel |
| `PROFILE_DIR` | Folder with the `NN-name.md` sections (the unit sets `/srv/profile-mcp/profile`) |
| `PROFILE_PROPOSALS_DIR` | Where `propose_fact` queues proposals, created on first use (the unit sets `/var/lib/profile-mcp/proposals`) |
| `PORT` | Local port the server listens on (the unit sets `8765`; nginx proxies to it) |

Proposed facts arrive as one Markdown file each in the proposals folder (`sudo ls /var/lib/profile-mcp/proposals`,
readable by root only). Read them as untrusted text, copy what you accept into a section by hand, then delete
the file. Nothing enters the profile automatically.

The server refuses to start if the signing key is shorter than 32 bytes or equal to the client secret, or if
the owner id is not all digits.

## 5. Start the service with systemd

```bash
sudo cp /opt/profile-mcp/deploy/profile-mcp.service /etc/systemd/system/profile-mcp.service
sudo systemctl daemon-reload
sudo systemctl enable --now profile-mcp
systemctl is-active profile-mcp          # active
systemd-analyze security profile-mcp     # hardening score for the unit
```

Check it answers locally and refuses anonymous calls:

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8765/mcp     # 401
```

## 6. Put nginx in front (HTTPS)

Install the two snippets from [`deploy/nginx-profile-mcp.conf`](../deploy/nginx-profile-mcp.conf): part (A)
goes in the `http` context, for example `/etc/nginx/conf.d/profile-mcp-limits.conf`; part (B) goes inside the
`server { }` block that listens on 443 for your domain (an `include` of a snippet file works well).

```bash
sudo nginx -t                  # syntax is ok
sudo systemctl reload nginx
```

The proxy exposes only the exact routes the server uses. Check from anywhere:

```bash
curl -s -o /dev/null -w "mcp %{http_code}\n"   https://profile.example.com/mcp                 # 401
curl -s -o /dev/null -w "panel %{http_code}\n" https://profile.example.com/panel               # 302 (to GitHub)
curl -s -o /dev/null -w "meta %{http_code}\n"  https://profile.example.com/.well-known/oauth-authorization-server   # 200
curl -s -o /dev/null -w "file %{http_code}\n"  https://profile.example.com/01-about-me.md      # 404 (never served as a file)
```

## 7. First login to the panel

Open `https://profile.example.com/panel`. It sends you to GitHub; sign in with the allowed account. You land
on "Apps connected to the profile", empty for now. A different GitHub account gets "Access denied".

## 8. Connect an AI app

Add the server as a **custom connector / remote MCP server** and paste `https://profile.example.com/mcp`.
Interfaces change often; look for "Connectors", "Integrations" or "MCP" in the app's settings.

| App | Where |
|---|---|
| claude.ai | Settings -> Connectors -> Add custom connector -> paste the address |
| ChatGPT | Settings -> Connectors (developer mode) -> add a custom MCP server -> paste the address, choose OAuth |
| Claude Code | `claude mcp add --transport http profile https://profile.example.com/mcp`, then authenticate from `/mcp` |

The app opens a page with its declared name and return domain and a **Sign in with GitHub** link. Only after
you sign in as the owner does the **consent screen** appear: one checkbox per section, all unticked. Tick the
sections it may read and approve; then GitHub is asked once more for the app's own login (often instant, because
GitHub skips its authorization screen for an app you already authorized). Section names and descriptions are never shown to anyone who has not signed in
([ADR 0009](adr/0009-sections-only-after-owner-login.md)).

Ask the app to "list my profile sections": it sees only the ticked ones. Ask for an unticked one and
it answers `unknown section; use list_sections`.

claude.ai, ChatGPT and loopback addresses for local clients are built in. Other apps need step 9.

## 9. Release a return address (an app the server does not know)

If an app uses a return address the server does not know, its login is refused. Open the panel: the attempt is
listed under **Apps waiting for approval**, with the domain in large type.

1. Click **Review and allow**. Check that the domain really belongs to the app you are connecting; the name an
   app declares is not verified.
2. Click **Allow**. Try connecting again: now you reach the consent screen and the GitHub login.

You can also paste an address by hand in the same panel section. Remove a released address in the list below
it; that stops new connections but does not disconnect an app that already works.

## 10. Revoke an app

In the panel, find the app and press **Revoke (cuts access now)**. Its grant is deleted and its tokens end;
the app's next call is refused. To change what an app can read without disconnecting it, tick or untick
sections and press **Save sections**; it applies on the next call.

Emergency stop for everything: `sudo systemctl stop profile-mcp`, or delete the OAuth App at
github.com/settings/developers (the owner login stops working too).

## 11. Read sections of the access log

The bottom of the panel lists the latest reads: time (UTC), app name and section. The text that was read is
never recorded.

## 12. Optional: a local MCP for sensitive data

Keep identity numbers, health data and the like on your own computer. Create a JSON file such as
[`examples/local-sensitive.json`](../examples/local-sensitive.json) (an object: section name -> any JSON) and
register the local server with a local-only app. It speaks stdio and never opens a port:

```bash
claude mcp add profile-local \
  -e PROFILE_LOCAL_FILE=/path/to/sensitive.json \
  -- uv run --directory /path/to/self-hosted-profile-mcp python -m profile_mcp.local
```

To keep the file encrypted at rest, set `PROFILE_LOCAL_DECRYPT_CMD` to a command that prints the decrypted
JSON when given the file path as its last argument. The command is run without a shell.

| Tool | Command |
|---|---|
| SOPS | `sops -d --output-type json` |
| age | `age -d -i /path/to/key.txt` |
| gpg | `gpg --quiet -d` |

## 13. Update

```bash
cd /opt/profile-mcp
sudo git pull --ff-only
sudo env UV_PYTHON_INSTALL_DIR=/opt/uv-python "$(command -v uv)" sync --frozen --no-dev
sudo systemctl restart profile-mcp
systemctl is-active profile-mcp
```

FastMCP is pinned to an exact version on purpose (the consent filter hooks into it). Read the release notes
and run the test suite (`uv run pytest`) on a copy before bumping the pin.

## 14. Back up

| What | Where | Why |
|---|---|---|
| Your profile folder | `/srv/profile-mcp/profile` | The content itself (keep it in version control too) |
| The environment file | `/etc/profile-mcp/env` | Secrets: store in a password manager, never in git |
| The state | `/var/lib/profile-mcp` | Grants, access log, released addresses. Restoring an old copy restores old grants, and tokens revoked since then may work again until they expire |

```bash
sudo systemctl stop profile-mcp
sudo tar czf profile-mcp-state-$(date +%Y%m%d).tgz -C /var/lib profile-mcp
sudo systemctl start profile-mcp
```

## Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `421 Misdirected Request` through nginx | The proxy must forward `Host: profile.example.com` (`proxy_set_header Host $host;`) and `PROFILE_BASE_URL` must use the same domain |
| The app says the redirect URI is invalid | The address is not on the built-in list: open the panel and release it (step 9) |
| `401` right after a successful login | The app has no grant: the consent screen was denied or no section ticked. Reconnect and tick at least one |
| "Access denied" at the panel | You signed in with an account whose numeric id is not `PROFILE_OWNER_GITHUB_ID` |
| Service does not start | `journalctl -u profile-mcp -n 50 --no-pager`: a missing variable or a signing key shorter than 32 bytes is named in the first lines |
| A section is missing from the consent screen | The file name must match `NN-lowercase-name.md` and be a regular file inside the folder (symlinks are skipped) |
