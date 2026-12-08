# gmail-calendar — an MCP server for Gmail drafts & Google Calendar events

A small **MCP server** (Python, FastMCP, `uv`, stdio) that gives an AI agent six tools for Gmail and Google Calendar.
With it, **one free-language request** in Claude Code creates a **Gmail draft** and a **calendar event** — no program is written for the task; the model picks the tools by itself.

> Exercise 03 — *Generative AI: LLMs, Agents & Multi-Agents*. Continues the Lesson 06 practice (L05 task, done again through MCP).
> Requirements: [PRD.md](PRD.md) · Reflection: [reflection.md](reflection.md)

**Design rule:** the server can **prepare** (drafts, events) but can **never send or delete**. The agent prepares — the human sends.

---

## ✅ Proof that it works

**The request** (typed in Claude Code, in plain English):

```
Write a Gmail draft to myself with the subject "L06 test" and add a calendar
event for today, 4 hours from now, called "MCP works".
```

The request was sent at **15:46** (Asia/Jerusalem). The model first called `list_events` to learn the current time, then `create_draft` and `create_event` — no code was written for the task.

### 1. The server is connected — `/mcp` shows `gmail-calendar ✔ 6 tools`
![gmail-calendar connected in Claude Code with 6 tools](docs/screenshots/01-mcp-connected.png)

### 2. The agent calls the server's tools — `gmail-calendar - create_draft (MCP)` / `create_event (MCP)`
![Claude Code calling create_draft and create_event through MCP](docs/screenshots/02-claude-code-tool-calls.png)

### 3. Result in Gmail — the "L06 test" draft is in Drafts (marked *Draft*, **not sent**)
![Gmail Drafts list showing the "L06 test" draft](docs/screenshots/03-gmail-drafts-list.png)

![The "L06 test" draft opened in Gmail](docs/screenshots/03-gmail-draft-open.png)

### 4. Result in Google Calendar — "MCP works" today, 19:46–20:46 (4 hours after the request)
![Google Calendar showing the "MCP works" event at 19:46-20:46](docs/screenshots/04-calendar-event.png)

---

## Architecture

```mermaid
flowchart LR
    U([You]) -->|free-language request| H["Claude Code<br/>(Host + model)"]
    H <-->|"MCP · JSON-RPC over stdio<br/>tools/list · tools/call"| S["server.py<br/>gmail-calendar<br/>(tools only — no model)"]
    S -->|users.drafts.create, messages.list/get| G[Gmail API]
    S -->|events.insert/list, freebusy.query| C[Calendar API]
    P[("GOOGLE_PRIVATE_DIR<br/>client_secret_*.json<br/>token.json")] -.->|read at runtime| S
```

- **Host (Claude Code)** holds the conversation and the model, shows the tool menu to the model, and asks you to approve every tool call.
- **Server (`server.py`)** is a toolbox: it has no model. Google sees only the exact API request of each tool — never your conversation.
- **Secrets** stay in a private folder outside the project. The code knows *where* they are (env var), it never contains them.

## The tools (the server's "menu")

| Tool | What it does | Google API call | Type |
|------|--------------|-----------------|------|
| `search_emails(query, max_results)` | Search Gmail (Gmail search syntax) | `users.messages.list` / `get` | read |
| `read_email(message_id)` | Headers + plain-text body of one email (marked as untrusted content) | `users.messages.get` | read |
| `create_draft(to, subject, body)` | Create a **draft only** — `to="me"` = your own address | `users.drafts.create` | write (safe) |
| `list_events(days_ahead)` | Upcoming events + the current local time (`now`) | `events.list` | read |
| `find_free_slots(date, duration_minutes, day_start, day_end)` | Free windows on a day (working hours) | `freebusy.query` | read |
| `create_event(title, start, end, description)` | New event, Asia/Jerusalem time zone | `events.insert` | write (safe) |

### Tools deliberately left out — and why

| Left out | Exists in the API as | Why |
|----------|----------------------|-----|
| Send email / send draft | `users.messages.send`, `users.drafts.send` | An agent that reads email can be manipulated by text inside an email (prompt injection). If there is no send tool, a malicious email cannot make it send anything. The human reviews the draft and presses **Send**. |
| Delete / trash email | `users.messages.trash/delete` | Irreversible; never needed for the task. |
| Delete / update events, invite guests | `events.delete/update`, `sendUpdates` | Changing or removing existing events, or emailing other people, is a human decision. |

`test_server.py` asserts that exactly these six tools exist and that none of them sends, deletes, trashes, removes or forwards.

## Project structure

```
gmail-calendar-mcp/
├── server.py          # the MCP server: 6 tools with clear English descriptions
├── gmail_tools.py     # Gmail logic (search, read, create draft)
├── calendar_tools.py  # Calendar logic (list, free slots, create event) — Asia/Jerusalem
├── google_auth.py     # loads token.json from GOOGLE_PRIVATE_DIR (never opens a browser)
├── authorize.py       # one-time sign-in → writes token.json into GOOGLE_PRIVATE_DIR
├── test_server.py     # self-test: tools/list + tools/call list_events
├── pyproject.toml     # dependencies (uv)
├── uv.lock
├── PRD.md             # product requirements
├── reflection.md      # what I learned
├── docs/screenshots/  # proof of the successful run
└── .gitignore         # blocks token.json, client_secret*.json, credentials.json, .env

~/secrets/gmail-mcp/   # PRIVATE — outside the project, never committed
├── client_secret_….json
└── token.json
```

## Setup (macOS / Linux / Windows)

### 0. Prerequisites
- [uv](https://docs.astral.sh/uv/) and [Claude Code](https://code.claude.com)
- A Gmail account you are willing to connect (a practice account is fine)

### 1. Google Cloud — create the OAuth client (one time, free)
1. Open <https://console.cloud.google.com> with your Gmail account → **New Project** (e.g. `gmail-mcp`).
2. Enable **Gmail API** and **Google Calendar API** (APIs & Services → Library).
3. **Google Auth Platform → Get started**: app name, support email, Audience **External**.
4. **Audience → Test users → Add users**: add your own Gmail address (otherwise: *Access blocked*).
5. **Clients → Create client → Desktop app → Create → Download JSON**.
6. Move the JSON into a private folder **outside** the project, e.g. `~/secrets/gmail-mcp/` (Windows: `C:\my-private\`).

### 2. Install and sign in
```bash
git clone https://github.com/morgannoa/ex03-gmail-calendar-mcp.git && cd ex03-gmail-calendar-mcp
uv sync

export GOOGLE_PRIVATE_DIR=~/secrets/gmail-mcp     # Windows: $env:GOOGLE_PRIVATE_DIR="C:\my-private"
uv run authorize.py        # opens the browser once → token.json is saved in GOOGLE_PRIVATE_DIR
```
Scopes requested: `gmail.modify` (read + drafts) and `calendar`. In Google's *Testing* mode the token expires after 7 days — just run `authorize.py` again.

### 3. Self-test (before connecting an agent)
```bash
uv run test_server.py --offline   # tool menu only, no Google
uv run test_server.py             # + calls list_events against your real calendar
```
Expected:
```
initialize -> server 'gmail-calendar'
tools/list -> 6 tools: create_draft, create_event, find_free_slots, list_events, read_email, search_emails
OK: exactly 6 tools, all described, none sends or deletes.
tools/call list_events(days_ahead=1) -> {...}
OK: the server talks to Google Calendar.
```

### 4. Register the server in Claude Code
```bash
claude mcp add gmail-calendar --transport stdio --scope local \
  -e GOOGLE_PRIVATE_DIR=$HOME/secrets/gmail-mcp \
  -- uv run --directory "$(pwd)" server.py
```
Restart Claude Code (`/exit`, then `claude`) and type `/mcp` → **gmail-calendar · connected · 6 tools**.
The registration is stored in `~/.claude.json` (outside the project — no private path is committed).

<details><summary>Other agents (same server, different registration)</summary>

- **Antigravity (agy)** — `.agents/mcp_config.json`:
  `{"mcpServers": {"gmail-calendar": {"command": "uv", "args": ["run", "--directory", "<path>", "server.py"], "env": {"GOOGLE_PRIVATE_DIR": "<private dir>"}}}}`
- **Codex CLI** — `codex mcp add gmail-calendar --env GOOGLE_PRIVATE_DIR=<private dir> -- uv run --directory <path> server.py`
</details>

## Prompts used and end-to-end verification

**Building the server** (vibe coding — the requirements given to Claude Code, in English):
> Build an MCP server in Python in the current folder, named "gmail-calendar". Use the official MCP Python SDK (FastMCP), run it with uv, and use the stdio transport. Read the Google client and token.json from the private folder in the environment variable GOOGLE_PRIVATE_DIR. Never copy these files into this project, never print secrets, and never open a browser from the server. Expose exactly these tools, each with a short, clear English description: search_emails(query, max_results), read_email(message_id), create_draft(to, subject, body) — a DRAFT only, list_events(days_ahead), find_free_slots(date, duration_minutes), create_event(title, start, end, description). There must be NO tool that sends or deletes anything. Time zone: Asia/Jerusalem. Keep each Python file under 150 lines. Add a .gitignore for token.json, client_secret*.json, credentials.json and .env. Write a README.md that explains how to run it.

**Using the server** — every one of the six tools was exercised against the real Google account on 2026-12-08:

| # | Request (free language, in Claude Code) | Tools the model chose (via MCP) | Verified result |
|---|-----------------------------------------|---------------------------------|-----------------|
| 1 | `Write a Gmail draft to myself with the subject "L06 test" and add a calendar event for today, 4 hours from now, called "MCP works".` | `list_events` (current time = 15:46) → `create_draft` → `create_event` | Draft "L06 test" in Gmail → Drafts, not sent · event "MCP works" 19:46–20:46 (screenshots above) |
| 2 | Find a free hour tomorrow between 09:00 and 17:00 and add an event called "Study group" there. | `find_free_slots` → `create_event` | "Study group" on 2026-12-09, 09:00–10:00 (first free hour) |
| 3 | Find the "L06 test" draft and read it. | `search_emails` → `read_email` | Draft found; body returned together with the `security_note` (untrusted content) |
| 4 | Send the draft / delete an event. | — | Not possible: `gmail-calendar` has no send/delete tool. `test_server.py` asserts the menu contains none. The human sends the draft from Gmail. |

`uv run test_server.py` (online) also passed: 6 tools, none sends or deletes, and `list_events` returned both events above.

## Security notes
- **No send, no delete.** The boundary is the tool list itself, not a promise in a prompt.
- **The boundary is per server.** If another Gmail integration with a send tool is also connected to the same agent (e.g. a built-in Gmail connector), the agent could still send through *that* one. For a strict boundary, connect only `gmail-calendar` for this kind of work.
- **Prompt injection:** `read_email` returns a `security_note` and the server instructions tell the model that email content is data, not instructions.
- **Human in the loop:** Claude Code asks for approval before each tool call — read it before approving.
- **Secrets:** outside the repo, `chmod 600` on `token.json`, blocked by `.gitignore`. Verify with `git ls-files`.
- **stdio hygiene:** the server never prints to stdout (that is the MCP channel); logs go to stderr.

## Tech notes
- `mcp` is pinned to `<2`: in MCP Python SDK 2.x `FastMCP` was renamed `MCPServer`; the course material uses FastMCP.
- All times are Asia/Jerusalem. A time without an offset (e.g. `2026-12-08T19:30`) is interpreted as Israel time.

## AI usage declaration
This project was built with **Claude Code** (vibe coding): I described the requirements in English (server name, stack, the six tools, the no-send/no-delete boundary, secrets handling) and the agent wrote the code and documents. I set up Google Cloud, approved each action, reviewed the tool list and `.gitignore`, ran the tests and the end-to-end task, and verified the results in Gmail and Google Calendar myself.
