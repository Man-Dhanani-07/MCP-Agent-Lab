"""
Feedback service — shared business logic for feedback submission.
Used by both FastAPI routes and MCP tool handlers.
"""

import json
import os
from datetime import datetime, timezone
from typing import Dict, Any, List

# ── Persistent storage path ──────────────────────────────────────────────────
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
FEEDBACK_FILE = os.path.join(DATA_DIR, "feedback.json")


def _ensure_data_dir() -> None:
    """Create data directory and seed file if they don't exist."""
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(FEEDBACK_FILE):
        with open(FEEDBACK_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)


def _load_feedback() -> List[Dict[str, Any]]:
    """Load all feedback entries from disk."""
    _ensure_data_dir()
    with open(FEEDBACK_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_feedback(entries: List[Dict[str, Any]]) -> None:
    """Persist feedback entries to disk."""
    _ensure_data_dir()
    with open(FEEDBACK_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)


def submit_feedback(name: str, message: str) -> Dict[str, Any]:
    """
    Save a new feedback entry.  Returns the saved entry with a timestamp.
    """
    name = name.strip()
    message = message.strip()

    if not name:
        return {"success": False, "error": "Name is required."}
    if not message:
        return {"success": False, "error": "Message is required."}

    entry: Dict[str, Any] = {
        "id": None,  # set below
        "name": name,
        "message": message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    entries = _load_feedback()
    entry["id"] = len(entries) + 1
    entries.append(entry)
    _save_feedback(entries)

    return {"success": True, "entry": entry}


def get_all_feedback() -> List[Dict[str, Any]]:
    """Return every feedback entry (newest first)."""
    return list(reversed(_load_feedback()))


def get_feedback_count() -> int:
    """Return total number of feedback entries."""
    return len(_load_feedback())
