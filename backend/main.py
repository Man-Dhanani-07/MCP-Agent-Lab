"""
FastAPI application — serves the HTML frontend and exposes REST endpoints
that mirror the MCP tool interface.

Run with:
    uvicorn main:app --reload --port 8000
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.mcp_tools import list_tools, invoke_tool, get_call_log
from backend.services.feedback import get_all_feedback

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger("fastapi_app")

# ═══════════════════════════════════════════════════════════════════════════════
# FastAPI app
# ═══════════════════════════════════════════════════════════════════════════════
app = FastAPI(
    title="MCP Research Platform",
    description="A research platform for studying SLM ↔ MCP interaction.",
    version="1.0.0",
)

# ── CORS (allow frontend on any origin during development) ────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Serve frontend static files ──────────────────────────────────────────────
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")


# ═══════════════════════════════════════════════════════════════════════════════
# REST endpoints
# ═══════════════════════════════════════════════════════════════════════════════

# ── Tool discovery ────────────────────────────────────────────────────────────
@app.get("/tools", tags=["MCP"])
async def get_tools():
    """Return all registered tools with their input schemas."""
    return {"tools": list_tools()}


# ── Unified tool invocation ───────────────────────────────────────────────────
class ToolInvokeRequest(BaseModel):
    name: str
    arguments: Dict[str, Any] = {}


@app.post("/invoke", tags=["MCP"])
async def invoke(req: ToolInvokeRequest):
    """
    Invoke a tool by name with structured arguments.
    Mirrors the MCP call_tool flow over REST.
    """
    logger.info("REST invoke  tool=%s  args=%s", req.name, req.arguments)
    return invoke_tool(req.name, req.arguments, debug=True)


# ── Individual convenience endpoints (call the same shared logic) ─────────────
class SearchRequest(BaseModel):
    query: str


@app.post("/api/search", tags=["Tools"])
async def api_search(req: SearchRequest):
    return invoke_tool("search_products", {"query": req.query})


class FeedbackRequest(BaseModel):
    name: str
    message: str


@app.post("/api/feedback", tags=["Tools"])
async def api_feedback(req: FeedbackRequest):
    return invoke_tool("submit_feedback", {"name": req.name, "message": req.message})


@app.get("/api/stats", tags=["Tools"])
async def api_stats():
    return invoke_tool("get_site_stats", {})


# ── Feedback listing ──────────────────────────────────────────────────────────
@app.get("/api/feedback/list", tags=["Tools"])
async def api_feedback_list():
    """Return all feedback entries (newest first)."""
    return {"success": True, "entries": get_all_feedback()}


# ── Call log (experimentation / debugging) ────────────────────────────────────
@app.get("/api/logs", tags=["Debug"])
async def api_logs(limit: int = 50):
    return {"logs": get_call_log(limit)}


# ── Frontend serving ─────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def serve_frontend():
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    return FileResponse(index_path)


# Mount frontend directory for any extra assets (CSS/JS/images)
if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
