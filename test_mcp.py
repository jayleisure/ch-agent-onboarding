"""Starts server.py over stdio and talks to it like an MCP client (what Claude would do)."""
import asyncio, json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params = StdioServerParameters(command="python", args=["server.py"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as sess:
            await sess.initialize()
            tools = await sess.list_tools()
            print("tools:", [t.name for t in tools.tools])
            await sess.call_tool("connect", {})
            res = await sess.call_tool("load_sample_data", {"users": 3000})
            print("load:", res.content[0].text)
            res = await sess.call_tool("run_query", {"sql": "SELECT event, count() AS n FROM onboarding_events GROUP BY event ORDER BY n DESC"})
            print("query:", res.content[0].text[:300])
            res = await sess.call_tool("session_report", {})
            print("report:", res.content[0].text)
asyncio.run(main())
