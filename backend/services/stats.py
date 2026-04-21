"""
Stats service — aggregates metrics from other services.
Used by both FastAPI routes and MCP tool handlers.
"""

from typing import Dict, Any
from backend.services.products import get_product_count, get_search_count
from backend.services.feedback import get_feedback_count


def get_site_stats() -> Dict[str, Any]:
    """
    Return high-level site statistics:
      • total products in catalogue
      • total searches performed this session
      • total feedback entries submitted
    """
    return {
        "total_products": get_product_count(),
        "total_searches": get_search_count(),
        "total_feedback": get_feedback_count(),
    }
