"""
MCP Tool Registry — single source of truth for every tool in the system.

Each tool is defined once here.  Both the FastAPI REST layer and the MCP
server read from this registry, so adding a new tool automatically exposes
it everywhere.

Design
------
* ``TOOL_REGISTRY`` — list of ``ToolDef`` dicts that carry name, description,
  input schema (JSON Schema), and a callable handler.
* ``invoke_tool(name, args)`` — validates inputs against the schema then
  delegates to the handler.
* ``list_tools()`` — returns the registry in a machine-readable format
  (without the handler reference) for agent discovery.
"""

from __future__ import annotations

import copy
import json
import logging
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, TypedDict

import jsonschema  # used for input validation

# ── Service imports (shared business logic) ──────────────────────────────────
from backend.services.products import search_products
from backend.services.feedback import submit_feedback, get_all_feedback
from backend.services.stats import get_site_stats

logger = logging.getLogger("mcp_tools")

# ── Execution log (in‑memory, newest first) ─────────────────────────────────
_call_log: List[Dict[str, Any]] = []


# ── Type definitions ─────────────────────────────────────────────────────────
class ToolDef(TypedDict):
    name: str
    description: str
    input_schema: Dict[str, Any]
    handler: Callable[..., Any]


# ═══════════════════════════════════════════════════════════════════════════════
# TOOL REGISTRY — add new tools here
# ═══════════════════════════════════════════════════════════════════════════════
TOOL_REGISTRY: List[ToolDef] = [
    # ── 1. Search Products ────────────────────────────────────────────────
    {
        "name": "search_products",
        "description": (
            "Search the product catalogue by keyword. Matches against "
            "product name, category, and description. Returns a list of "
            "matching products with id, name, category, price, and description."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search keyword (e.g. 'headphones', 'sports', 'USB').",
                }
            },
            "required": ["query"],
        },
        "handler": lambda query: search_products(query),
    },
    # ── 2. Submit Feedback ────────────────────────────────────────────────
    {
        "name": "submit_feedback",
        "description": (
            "Submit user feedback. Saves the feedback entry with a "
            "timestamp to persistent storage. Both name and message are required."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the person submitting feedback.",
                },
                "message": {
                    "type": "string",
                    "description": "The feedback message content.",
                },
            },
            "required": ["name", "message"],
        },
        "handler": lambda name, message: submit_feedback(name, message),
    },
    # ── 3. Get Site Stats ─────────────────────────────────────────────────
    {
        "name": "get_site_stats",
        "description": (
            "Retrieve site-wide statistics including total product count, "
            "total searches performed this session, and total feedback entries."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
        "handler": lambda: get_site_stats(),
    },
]


# ═══════════════════════════════════════════════════════════════════════════════
# PUBLIC API
# ═══════════════════════════════════════════════════════════════════════════════

def list_tools() -> List[Dict[str, Any]]:
    """Return the registry without handler references (safe for JSON)."""
    return [
        {
            "name": t["name"],
            "description": t["description"],
            "input_schema": t["input_schema"],
        }
        for t in TOOL_REGISTRY
    ]


def get_tool(name: str) -> Optional[ToolDef]:
    """Look up a tool by name."""
    for t in TOOL_REGISTRY:
        if t["name"] == name:
            return t
    return None


def invoke_tool(name: str, arguments: Dict[str, Any], *, debug: bool = False) -> Dict[str, Any]:
    """
    Validate inputs against the tool's JSON Schema, invoke the handler,
    and return a structured result envelope.

    Parameters
    ----------
    name : str
        Tool name (must exist in the registry).
    arguments : dict
        Keyword arguments to pass to the tool handler.
    debug : bool
        If True the raw inputs/outputs are included in the response.

    Returns
    -------
    dict  with keys ``success``, ``result`` or ``error``, and optionally ``debug``.
    """
    tool = get_tool(name)
    if tool is None:
        return {"success": False, "error": f"Unknown tool: {name}"}

    # ── Schema validation ─────────────────────────────────────────────────
    try:
        jsonschema.validate(instance=arguments, schema=tool["input_schema"])
    except jsonschema.ValidationError as exc:
        return {"success": False, "error": f"Input validation failed: {exc.message}"}

    # ── Invocation ────────────────────────────────────────────────────────
    log_entry: Dict[str, Any] = {
        "tool": name,
        "arguments": copy.deepcopy(arguments),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "success": False,
        "error": None,
    }

    try:
        result = tool["handler"](**arguments)
        log_entry["success"] = True
        _call_log.insert(0, log_entry)

        envelope: Dict[str, Any] = {"success": True, "result": result}
        if debug:
            envelope["debug"] = {"input": arguments, "output": result}
        return envelope

    except Exception as exc:  # noqa: BLE001
        logger.exception("Tool %s raised an exception", name)
        log_entry["error"] = str(exc)
        _call_log.insert(0, log_entry)
        return {"success": False, "error": str(exc)}


def get_call_log(limit: int = 50) -> List[Dict[str, Any]]:
    """Return the most recent *limit* tool invocation log entries."""
    return _call_log[:limit]
