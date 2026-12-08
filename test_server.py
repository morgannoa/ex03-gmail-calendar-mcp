"""Self-test: start the MCP server over stdio, list its tools, call list_events.

    GOOGLE_PRIVATE_DIR=~/secrets/gmail-mcp uv run test_server.py
    uv run test_server.py --offline     # only checks the tool menu (no Google)
"""

import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
EXPECTED = {
    "search_emails",
    "read_email",
    "create_draft",
    "list_events",
    "find_free_slots",
    "create_event",
}
FORBIDDEN_WORDS = ("send", "delete", "trash", "remove", "forward")


async def main(offline: bool) -> None:
    params = StdioServerParameters(
        command=sys.executable, args=[str(HERE / "server.py")], env=dict(os.environ)
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            print(f"initialize -> server '{init.serverInfo.name}'")

            tools = (await session.list_tools()).tools
            names = sorted(t.name for t in tools)
            print(f"tools/list -> {len(names)} tools: {', '.join(names)}")
            assert set(names) == EXPECTED, f"unexpected tool set: {names}"
            bad = [n for n in names if any(w in n for w in FORBIDDEN_WORDS)]
            assert not bad, f"forbidden tools exposed: {bad}"
            assert all(t.description for t in tools), "every tool needs a description"
            print("OK: exactly 6 tools, all described, none sends or deletes.")

            if offline:
                return
            result = await session.call_tool("list_events", {"days_ahead": 1})
            print("tools/call list_events(days_ahead=1) ->")
            for item in result.content:
                print(getattr(item, "text", item))
            assert not result.isError, "list_events returned an error"
            print("OK: the server talks to Google Calendar.")


if __name__ == "__main__":
    asyncio.run(main(offline="--offline" in sys.argv))
