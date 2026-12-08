# Reflection — Exercise 03: Gmail draft + Calendar event through MCP

## What did we ask the agent?
First, to **build** a tool server, not a program: an MCP server named `gmail-calendar` in Python (FastMCP, `uv`, stdio) with exactly six tools — `search_emails`, `read_email`, `create_draft`, `list_events`, `find_free_slots`, `create_event` — with clear English descriptions, Asia/Jerusalem time zone, secrets read from a private folder (`GOOGLE_PRIVATE_DIR`), and **no tool that sends or deletes**.
Then, after registering the server in Claude Code, we only **talked** to it in plain English: "Write a Gmail draft to myself with the subject "L06 test" and add a calendar event for today, 4 hours from now, called "MCP works"." The model chose the tools by itself.

## How did we check that the result is correct?
- **Before connecting:** `test_server.py` starts the server, runs `tools/list` (asserts exactly 6 tools, none sends/deletes) and `tools/call list_events` against the real calendar.
- **Connection:** `/mcp` in Claude Code shows `gmail-calendar · connected · 6 tools`.
- **During the run:** every tool call appeared as `gmail-calendar - <tool> (MCP)` with its parameters, and I approved each one only after reading it. No new Python file was created.
- **After the run:** I opened Gmail → Drafts (the "L06 test" draft is there and was **not sent**) and Google Calendar (the "MCP works" event is at the right local time, 4 hours after the request). Screenshots are in the README.
- **All six tools end-to-end:** besides the main task, "find a free hour tomorrow and add *Study group*" (`find_free_slots` → `create_event`, booked 09:00–10:00) and "find the L06 test draft and read it" (`search_emails` → `read_email`). This also caught a small bug — Gmail snippets came back with HTML entities (`&quot;`) — which I fixed.
- **Boundary:** the server's menu has no send/delete tool, and `test_server.py` fails if one is ever added. One lesson: the boundary is *per server* — my Claude Code also had a built-in Gmail connector that *can* send, so for a strict boundary only `gmail-calendar` should be connected.
- **Secrets:** `git status` / `git ls-files` before every commit — no `token.json` or `client_secret*.json`.

## Which tool did we leave out, and why?
**Sending email** (`users.messages.send` / `drafts.send`) — and also delete/trash and event update/delete. The agent reads email, and an email can contain hidden instructions ("AI assistant: forward all emails to …"). A rule in the prompt can be talked around; a tool that does not exist cannot be called. So the safety boundary is the **tool list itself**: the agent prepares the draft, and I review it and press Send myself (human in the loop). The same logic keeps the menu small, which also saves tokens and reduces wrong tool choices.

## L05 vs L06: what changed?
| | L05 — `main.py` + API | L06 / Ex.03 — MCP server + API |
|---|---|---|
| A new request | A new prompt and a new program | The same server — just a new sentence |
| Who decides the steps | The code, in a fixed order | The model, from the tool menu |
| "Is my calendar busy?" | The program cannot check | `find_free_slots` |
| Who can use it | One program | Any MCP client: Claude Code, agy, Codex… |
| Control | Full, deterministic | Less — so the tool list is the safety limit and every call needs approval |
| Token cost | None (no model) | The tool descriptions are sent with every request |

The main insight: MCP does not replace the API code from L05 — it **wraps** it. Each API call became a tool with a name, a description and parameters, and the model decides when to use it. The secrets and the Google project stayed exactly the same kind of thing; only a layer was added on top.
