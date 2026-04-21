"""
AI Agent Demo - Simulates an AI agent interacting with the MCP Research Platform.

This script demonstrates TWO ways an AI agent can interact with the platform:

  1. REST API mode  - Simple HTTP calls (works immediately, no MCP needed)
  2. MCP SSE mode   - Uses the Model Context Protocol (requires mcp_server.py running)

Usage:
    # REST mode (only needs FastAPI on port 8000)
    python ai_agent_demo.py --mode rest

    # MCP mode (needs mcp_server.py running on port 8001)
    python ai_agent_demo.py --mode mcp
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import os
import time

# Fix Windows console encoding
if sys.platform == "win32":
    os.system("")  # Enable ANSI escape codes on Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# ============================================================================
# ANSI colors for pretty terminal output
# ============================================================================
class C:
    HEADER  = "\033[95m"
    BLUE    = "\033[94m"
    CYAN    = "\033[96m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    RED     = "\033[91m"
    BOLD    = "\033[1m"
    END     = "\033[0m"


def banner():
    print(f"""
{C.CYAN}{C.BOLD}+--------------------------------------------------------------+
|           [AI]  AI Agent Demo - MCP Research Platform         |
|          Simulating autonomous AI tool invocations             |
+--------------------------------------------------------------+{C.END}
""")


def step(num: int, title: str):
    print(f"\n{C.BOLD}{C.YELLOW}--- Step {num}: {title} ---{C.END}")
    time.sleep(1)


def success(msg: str):
    print(f"  {C.GREEN}[OK] {msg}{C.END}")


def info(msg: str):
    print(f"  {C.BLUE}[..] {msg}{C.END}")


def show_result(data, indent=4):
    formatted = json.dumps(data, indent=2, default=str)
    for line in formatted.split("\n"):
        print(f"  {C.CYAN}{' ' * indent}{line}{C.END}")


# ============================================================================
# MODE 1: REST API Agent
# ============================================================================

def run_rest_agent():
    """Simulate an AI agent using the REST API (port 8000)."""
    import urllib.request

    BASE = "http://127.0.0.1:8000"

    def api_get(path: str) -> dict:
        req = urllib.request.Request(f"{BASE}{path}")
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode())

    def api_post(path: str, body: dict) -> dict:
        data = json.dumps(body).encode()
        req = urllib.request.Request(
            f"{BASE}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode())

    banner()
    print(f"{C.HEADER}Mode: REST API (http://127.0.0.1:8000){C.END}")

    # -- Step 1: Discover tools ------------------------------------------------
    step(1, "Discovering available tools")
    info("GET /tools - asking the server what tools exist...")
    time.sleep(0.5)

    tools = api_get("/tools")
    for t in tools["tools"]:
        success(f"Found tool: {C.BOLD}{t['name']}{C.END}{C.GREEN} - {t['description'][:60]}...")

    # -- Step 2: Search products -----------------------------------------------
    step(2, "Searching for products")
    queries = ["headphones", "sports", "USB"]

    for q in queries:
        info(f'Searching for "{q}"...')
        time.sleep(0.5)
        result = api_post("/api/search", {"query": q})
        if result["success"]:
            matches = result["result"]["matches"]
            success(f'Found {len(matches)} product(s) for "{q}"')
            for p in matches[:2]:
                print(f"    {C.CYAN}  -> {p['name']} - ${p['price']} ({p['category']}){C.END}")
            if len(matches) > 2:
                print(f"    {C.CYAN}     ... and {len(matches) - 2} more{C.END}")
        else:
            print(f"  {C.RED}[FAIL] Search failed: {result.get('error')}{C.END}")

    # -- Step 3: Submit feedback -----------------------------------------------
    step(3, "Submitting feedback as an AI agent")
    feedback_data = {
        "name": "AI-Agent-Demo",
        "message": "Automated test: All tools are accessible and functioning correctly via REST API. Response times are excellent.",
    }
    info(f"Submitting feedback as '{feedback_data['name']}'...")
    time.sleep(0.5)

    result = api_post("/api/feedback", feedback_data)
    if result["success"]:
        success("Feedback submitted successfully!")
        show_result(result["result"])
    else:
        print(f"  {C.RED}[FAIL] Failed: {result.get('error')}{C.END}")

    # -- Step 4: Check site stats ----------------------------------------------
    step(4, "Retrieving site statistics")
    info("GET /api/stats - checking platform metrics...")
    time.sleep(0.5)

    result = api_get("/api/stats")
    if result["success"]:
        stats = result["result"]
        success(f"Total products:  {stats['total_products']}")
        success(f"Total searches:  {stats['total_searches']}")
        success(f"Total feedback:  {stats['total_feedback']}")
    else:
        print(f"  {C.RED}[FAIL] Failed: {result.get('error')}{C.END}")

    # -- Step 5: Check call logs -----------------------------------------------
    step(5, "Reviewing call logs")
    info("GET /api/logs - checking what was recorded...")
    time.sleep(0.5)

    result = api_get("/api/logs")
    logs = result.get("logs", [])
    success(f"Found {len(logs)} log entries")
    for log in logs[:5]:
        status = f"{C.GREEN}SUCCESS{C.END}" if log["success"] else f"{C.RED}FAIL{C.END}"
        print(f"    {C.CYAN}  -> {log['tool']}{C.END} - args: {json.dumps(log['arguments'])} - {status}")

    # -- Done ------------------------------------------------------------------
    print(f"""
{C.GREEN}{C.BOLD}+--------------------------------------------------------------+
|       [OK]  AI Agent Demo Complete - All Tools Working!       |
+--------------------------------------------------------------+{C.END}

{C.YELLOW}The AI agent successfully:{C.END}
  1. Discovered 3 tools via the /tools endpoint
  2. Performed 3 product searches
  3. Submitted feedback automatically
  4. Retrieved site statistics
  5. Reviewed the call logs

{C.CYAN}All actions are now visible in the frontend!
Open {C.BOLD}http://127.0.0.1:8000/{C.END}{C.CYAN} and check the Call Logs tab.{C.END}
""")


# ============================================================================
# MODE 2: MCP Protocol Agent
# ============================================================================

async def run_mcp_agent():
    """Simulate an AI agent using the MCP protocol (port 8001)."""
    try:
        from mcp.client.session import ClientSession
        from mcp.client.sse import sse_client
    except ImportError:
        print(f"{C.RED}Error: MCP client library not installed.{C.END}")
        print(f"{C.YELLOW}Install it with: pip install mcp{C.END}")
        return

    banner()
    print(f"{C.HEADER}Mode: MCP Protocol (SSE on http://127.0.0.1:8001/sse){C.END}")

    # -- Connect to MCP server -------------------------------------------------
    step(1, "Connecting to MCP server via SSE")
    info("Establishing SSE connection to http://127.0.0.1:8001/sse ...")

    async with sse_client("http://127.0.0.1:8001/sse") as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            success("Connected to MCP server!")

            # -- Step 2: List tools ----------------------------------------
            step(2, "Discovering tools via MCP list_tools")
            tools_result = await session.list_tools()
            for tool in tools_result.tools:
                success(f"Found tool: {C.BOLD}{tool.name}{C.END}{C.GREEN} - {tool.description[:60]}...")

            # -- Step 3: Search products -----------------------------------
            step(3, "Calling search_products via MCP")
            queries = ["headphones", "keyboard", "sports"]

            for q in queries:
                info(f'MCP call_tool: search_products(query="{q}")...')
                time.sleep(0.5)
                result = await session.call_tool("search_products", {"query": q})
                text = result.content[0].text
                data = json.loads(text)
                if data["success"]:
                    matches = data["result"]["matches"]
                    success(f'Found {len(matches)} product(s) for "{q}"')
                    for p in matches[:2]:
                        print(f"    {C.CYAN}  -> {p['name']} - ${p['price']}{C.END}")
                else:
                    print(f"  {C.RED}[FAIL] {data.get('error')}{C.END}")

            # -- Step 4: Submit feedback -----------------------------------
            step(4, "Submitting feedback via MCP")
            info("MCP call_tool: submit_feedback(name='MCP-Agent', message='...')...")
            time.sleep(0.5)
            result = await session.call_tool("submit_feedback", {
                "name": "MCP-Agent",
                "message": "Automated MCP test: Successfully connected via SSE transport and invoked all tools.",
            })
            text = result.content[0].text
            data = json.loads(text)
            if data["success"]:
                success("Feedback submitted via MCP!")
            else:
                print(f"  {C.RED}[FAIL] {data.get('error')}{C.END}")

            # -- Step 5: Get stats -----------------------------------------
            step(5, "Getting site stats via MCP")
            info("MCP call_tool: get_site_stats()...")
            time.sleep(0.5)
            result = await session.call_tool("get_site_stats", {})
            text = result.content[0].text
            data = json.loads(text)
            if data["success"]:
                stats = data["result"]
                success(f"Total products:  {stats['total_products']}")
                success(f"Total searches:  {stats['total_searches']}")
                success(f"Total feedback:  {stats['total_feedback']}")

    print(f"""
{C.GREEN}{C.BOLD}+--------------------------------------------------------------+
|      [OK]  MCP Agent Demo Complete - Protocol Working!        |
+--------------------------------------------------------------+{C.END}

{C.YELLOW}The AI agent successfully connected via MCP (SSE) and:{C.END}
  1. Listed all available tools
  2. Searched for products (3 queries)
  3. Submitted feedback
  4. Retrieved site statistics

{C.CYAN}All actions are logged! Check the Call Logs tab in the frontend.{C.END}
""")


# ============================================================================
# CLI
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="AI Agent Demo - interact with MCP Research Platform"
    )
    parser.add_argument(
        "--mode",
        choices=["rest", "mcp"],
        default="rest",
        help="'rest' = HTTP API on port 8000 (default), 'mcp' = MCP SSE on port 8001",
    )
    args = parser.parse_args()

    if args.mode == "rest":
        run_rest_agent()
    else:
        asyncio.run(run_mcp_agent())


if __name__ == "__main__":
    main()
