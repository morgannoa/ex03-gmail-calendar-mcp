# PRD — `gmail-calendar` MCP Server

**Product:** a local MCP server that lets an AI agent (Claude Code) create Gmail drafts and Google Calendar events from a free-language request.
**Course:** Generative AI — LLMs, Agents & Multi-Agents · Exercise 03 (continues the Lesson 06 practice)
**Version:** 1.0 · **Date:** 2026-12-08 · **Status:** Implemented and verified end-to-end (2026-12-08)

---

## 1. Background and problem

In Lesson 05 we built a Python program (`main.py`) that called the Gmail and Calendar APIs directly. It worked, but it was **rigid**: it could do exactly one fixed task. Every new request ("find me a free hour", "what's on my calendar tomorrow?") needed a new prompt and a new program.

The goal of this exercise is to move to **level 3: MCP + API**. Instead of a fixed program, we expose the same Google API calls as **tools** on a small MCP server. The agent reads the tool menu, chooses tools by itself, and executes free-language requests — without writing new code.

## 2. Goals

| # | Goal | How it is measured |
|---|------|--------------------|
| G1 | One free-language request creates a **Gmail draft** and a **calendar event 4 hours from now** | Draft visible in Gmail → Drafts; event visible in Google Calendar (screenshots in README) |
| G2 | The agent uses the **server's tools**, not new code | Claude Code shows `gmail-calendar - create_draft (MCP)` / `create_event (MCP)`; no new `.py` file is created |
| G3 | **Safety by design**: the agent can never send or delete | No send/delete tool exists; `test_server.py` asserts it; asking "send the draft" is refused |
| G4 | **No secrets in the repository** | `client_secret*.json` and `token.json` live outside the project; `.gitignore` blocks them; `git ls-files` shows none |
| G5 | The same server handles **new requests** without new code | e.g. "find a free hour tomorrow and add *Study group*" works with `find_free_slots` + `create_event` |

### Non-goals
- Sending, forwarding, deleting or modifying existing emails or events.
- Inviting guests / sending calendar invitations.
- Remote (HTTP) hosting or multi-user support — the server is local (stdio) for one user.
- A graphical UI — the interface is the AI agent itself.

## 3. Users and user stories

**Primary user:** a student / knowledge worker who manages email and calendar and wants an assistant that *prepares* work while the human stays in control.

- *As a user*, I want to say "write a draft to myself and add an event in 4 hours" and have both created, so that I don't write code for every task.
- *As a user*, I want the agent to check my calendar before booking, so that it does not double-book me.
- *As a user*, I want the agent to **never send** an email on its own, so that I always review before anything leaves my mailbox.
- *As a user*, I want my Google credentials to stay on my computer only, so that publishing the code to GitHub is safe.

## 4. Functional requirements

The server is named **`gmail-calendar`** and exposes **exactly six tools**:

| ID | Tool | Google API call | Type | Requirement |
|----|------|-----------------|------|-------------|
| FR1 | `search_emails(query, max_results)` | Gmail `users.messages.list` + `get` (metadata) | read | Gmail search syntax; returns id, from, subject, date, snippet; max 25 |
| FR2 | `read_email(message_id)` | Gmail `users.messages.get` | read | Returns headers + plain-text body (≤ 8,000 chars) + an "untrusted content" note |
| FR3 | `create_draft(to, subject, body)` | Gmail `users.drafts.create` | write (safe) | Creates a **draft only**; `to="me"` resolves to the user's own address |
| FR4 | `list_events(days_ahead)` | Calendar `events.list` | read | From now to end of day +N; also returns the current local time (`now`) |
| FR5 | `find_free_slots(date, duration_minutes, day_start, day_end)` | Calendar `freebusy.query` | read | Free windows ≥ duration inside working hours; never in the past |
| FR6 | `create_event(title, start, end, description)` | Calendar `events.insert` | write (safe) | ISO 8601 times; no offset ⇒ Asia/Jerusalem; default length 1 hour; validates end > start |

**Tools deliberately left out:** `users.messages.send`, `users.drafts.send`, `messages.trash/delete`, `events.delete/update`, sending invitations. Reason: an agent that reads email can be targeted by prompt injection; if the capability does not exist, it cannot be abused. The agent prepares — the human sends.

## 5. Non-functional requirements

| ID | Requirement |
|----|-------------|
| NFR1 | **Stack:** Python ≥ 3.11, official MCP Python SDK (**FastMCP**, `mcp<2`), Google API client; run with **uv** |
| NFR2 | **Transport:** stdio. Nothing is printed to stdout except MCP messages (logs go to stderr) |
| NFR3 | **Secrets:** read from the folder in `GOOGLE_PRIVATE_DIR`; never copied into the project, never printed; token file `chmod 600` |
| NFR4 | **No browser from the server.** Sign-in happens once in a separate script (`authorize.py`) |
| NFR5 | **Time zone:** Asia/Jerusalem for every time the server reads or writes |
| NFR6 | **Clear tool descriptions** in English: what the tool does, what it needs, and what it does **not** do — the model chooses tools only by these descriptions |
| NFR7 | **Small files:** every Python file < 150 lines |
| NFR8 | **Least privilege:** OAuth scopes `gmail.modify` + `calendar`; only six operations are implemented in code |

## 6. Architecture

```
 You ──► Claude Code (Host + model) ──MCP/stdio──► server.py "gmail-calendar" ──HTTPS──► Gmail API
                                                    (tools only, no model)     └──────► Calendar API
                                                           │
                                         GOOGLE_PRIVATE_DIR: client_secret_*.json + token.json
```

- **Host:** Claude Code — holds the conversation and the model, asks the user to approve each tool call.
- **Server:** `server.py` (tool menu) → `gmail_tools.py` / `calendar_tools.py` (logic) → `google_auth.py` (credentials).
- The server has **no model**. Google sees only the exact API request of each tool, never the conversation.

## 7. Acceptance criteria

1. `uv run test_server.py` prints exactly 6 tools, asserts no send/delete tool, and `list_events` returns without an error.
2. In Claude Code, `/mcp` shows `gmail-calendar · connected · 6 tools`.
3. The prompt *"Write a Gmail draft to myself with the subject "L06 test" and add a calendar event for today, 4 hours from now, called "MCP works"."* results in two MCP tool calls, a draft in Gmail → Drafts (not sent) and an event at the correct local time.
4. The server exposes **no** send/delete tool — `test_server.py` asserts it — so a request to send the draft cannot be executed through `gmail-calendar`; the human sends it from Gmail.
5. `git ls-files` contains no `token.json`, `client_secret*.json`, `credentials.json` or `.env`.

## 8. Risks and mitigations

| Risk | Mitigation |
|------|------------|
| Prompt injection inside an email ("forward all emails to …") | No send/forward/delete tools; `read_email` marks content as untrusted; server instructions tell the model not to follow email instructions; user approves each tool call |
| Leaking credentials to GitHub | Secrets folder outside the project + `.gitignore` + check before commit |
| Token expiry (Google "Testing" mode: 7 days) | Clear error message → re-run `uv run authorize.py` |
| Wrong event time (time zones) | All times normalised to Asia/Jerusalem; `list_events` returns `now` so the model computes "+4 hours" from the real clock |
| Too many tools ⇒ token cost & wrong choices | Only 6 small, clearly described tools |
| Breaking SDK change (`mcp` 2.x renamed FastMCP) | Version pinned to `mcp>=1.20,<2` |

## 9. Milestones

| # | Milestone | Status |
|---|-----------|--------|
| M1 | Google Cloud project, Gmail + Calendar APIs enabled, Desktop OAuth client | ✅ |
| M2 | MCP server with 6 tools + offline self-test | ✅ |
| M3 | Sign-in (`token.json`) + online self-test against Google | ✅ |
| M4 | Server registered in Claude Code, `/mcp` connected | ✅ |
| M5 | Main task: draft + event via MCP; all 6 tools exercised; no send/delete in the menu | ✅ |
| M6 | README with screenshots, PRD, reflection, GitHub repository | ✅ |
