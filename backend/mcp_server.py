"""
MCP Server — exposes every tool in ``mcp_tools.TOOL_REGISTRY`` over the
Model Context Protocol.

Supports two transport modes selectable via CLI:

    python mcp_server.py --transport sse      # default — SSE on port 8001
    python mcp_server.py --transport stdio     # stdin/stdout for local agents

The tool logic is *identical* regardless of transport — only the
startup / connection layer changes.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
import os

# ── Ensure the backend package root is on sys.path ──────────────────────────
sys.path.insert(0, os.path.dirname(__file__))

from mcp.server import Server
from mcp.types import Tool, TextContent

from backend.mcp_tools import TOOL_REGISTRY, invoke_tool

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger("mcp_server")

# ═══════════════════════════════════════════════════════════════════════════════
# Server instance
# ═══════════════════════════════════════════════════════════════════════════════
server = Server("mcp-research-platform")


# ── list_tools handler ────────────────────────────────────────────────────────
@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """Return every registered tool as an MCP ``Tool`` object."""
    tools: list[Tool] = []
    for t in TOOL_REGISTRY:
        tools.append(
            Tool(
                name=t["name"],
                description=t["description"],
                inputSchema=t["input_schema"],
            )
        )
    return tools


# ── call_tool handler ─────────────────────────────────────────────────────────
@server.call_tool()
async def handle_call_tool(name: str, arguments: dict | None) -> list[TextContent]:
    """Invoke a tool by name and return the result as JSON text."""
    arguments = arguments or {}
    logger.info("call_tool  name=%s  args=%s", name, arguments)

    result = invoke_tool(name, arguments, debug=True)

    return [TextContent(type="text", text=json.dumps(result, indent=2, default=str))]


# ═══════════════════════════════════════════════════════════════════════════════
# Transport bootstrap
# ═══════════════════════════════════════════════════════════════════════════════

async def run_sse(host: str = "0.0.0.0", port: int = 8001) -> None:
    """Start the MCP server with SSE (Server-Sent Events) transport."""
    from mcp.server.sse import SseServerTransport
    from starlette.applications import Starlette
    from starlette.routing import Mount, Route
    import uvicorn

    sse = SseServerTransport("/messages/")

    async def handle_sse(request):
        async with sse.connect_sse(
            request.scope, request.receive, request._send
        ) as streams:
            await server.run(
                streams[0], streams[1], server.create_initialization_options()
            )

    starlette_app = Starlette(
        debug=True,
        routes=[
            Route("/sse", endpoint=handle_sse),
            Mount("/messages/", app=sse.handle_post_message),
        ],
    )

    config = uvicorn.Config(starlette_app, host=host, port=port, log_level="info")
    srv = uvicorn.Server(config)
    logger.info("MCP SSE server starting on http://%s:%s", host, port)
    await srv.serve()


async def run_stdio() -> None:
    """Start the MCP server with stdio transport (for local agents)."""
    from mcp.server.stdio import stdio_server

    async with stdio_server() as (read_stream, write_stream):
        logger.info("MCP stdio server running — waiting for input on stdin …")
        await server.run(
            read_stream, write_stream, server.create_initialization_options()
        )


# ═══════════════════════════════════════════════════════════════════════════════
# CLI entry point
# ═══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    parser = argparse.ArgumentParser(description="MCP Research Platform Server")
    parser.add_argument(
        "--transport",
        choices=["sse", "stdio"],
        default="sse",
        help="Transport mode (default: sse)",
    )
    parser.add_argument("--host", default="0.0.0.0", help="SSE bind host")
    parser.add_argument("--port", type=int, default=8001, help="SSE bind port")
    args = parser.parse_args()

    if args.transport == "sse":
        asyncio.run(run_sse(host=args.host, port=args.port))
    else:
        asyncio.run(run_stdio())


if __name__ == "__main__":
    main()
