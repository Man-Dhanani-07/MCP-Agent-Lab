"""
Product service — shared business logic for product search.
Used by both FastAPI routes and MCP tool handlers.
"""

from typing import List, Dict, Any
import re

# ── In‑memory product catalogue (~15 items) ──────────────────────────────────
PRODUCTS: List[Dict[str, Any]] = [
    {"id": 1,  "name": "Wireless Bluetooth Headphones",  "category": "Electronics",  "price": 49.99,  "description": "Noise-cancelling over-ear headphones with 30h battery life."},
    {"id": 2,  "name": "Mechanical Gaming Keyboard",     "category": "Electronics",  "price": 89.99,  "description": "RGB backlit keyboard with Cherry MX Blue switches."},
    {"id": 3,  "name": "Ergonomic Office Chair",          "category": "Furniture",    "price": 299.99, "description": "Adjustable lumbar support, mesh back, 5-year warranty."},
    {"id": 4,  "name": "Stainless Steel Water Bottle",    "category": "Kitchen",      "price": 24.99,  "description": "Double-walled vacuum insulated, 750 ml capacity."},
    {"id": 5,  "name": "Running Shoes — Ultralight",      "category": "Sports",       "price": 119.99, "description": "Breathable mesh upper with responsive cushioning."},
    {"id": 6,  "name": "Organic Green Tea (100 bags)",     "category": "Food",         "price": 12.99,  "description": "Premium Japanese sencha, individually wrapped."},
    {"id": 7,  "name": "USB-C Hub 7-in-1",                "category": "Electronics",  "price": 34.99,  "description": "HDMI, USB 3.0, SD card reader, PD charging."},
    {"id": 8,  "name": "Standing Desk Converter",          "category": "Furniture",    "price": 179.99, "description": "Height-adjustable sit-stand riser for any desk."},
    {"id": 9,  "name": "Yoga Mat — Extra Thick",           "category": "Sports",       "price": 29.99,  "description": "6 mm eco-friendly TPE, non-slip surface."},
    {"id": 10, "name": "LED Desk Lamp",                    "category": "Electronics",  "price": 39.99,  "description": "Touch dimmer, 5 colour temperatures, USB charging port."},
    {"id": 11, "name": "Ceramic Coffee Mug Set (4)",       "category": "Kitchen",      "price": 27.99,  "description": "Handcrafted 350 ml mugs in pastel colours."},
    {"id": 12, "name": "Bluetooth Fitness Tracker",        "category": "Sports",       "price": 59.99,  "description": "Heart-rate, SpO2, sleep tracking, 7-day battery."},
    {"id": 13, "name": "Noise Machine — White Noise",      "category": "Electronics",  "price": 44.99,  "description": "20 soothing sounds, auto-off timer, compact design."},
    {"id": 14, "name": "Bamboo Cutting Board Set",         "category": "Kitchen",      "price": 19.99,  "description": "3-piece set, juice grooves, easy-grip handles."},
    {"id": 15, "name": "Portable Camping Lantern",         "category": "Sports",       "price": 22.99,  "description": "Solar + USB rechargeable, collapsible, waterproof."},
]

# ── Metrics counter ──────────────────────────────────────────────────────────
_search_count: int = 0


def search_products(query: str) -> Dict[str, Any]:
    """
    Search the product catalogue.  Matches against name, category, and
    description (case-insensitive).  Returns matching products and metadata.
    """
    global _search_count
    _search_count += 1

    query_lower = query.strip().lower()
    if not query_lower:
        return {"matches": PRODUCTS, "total": len(PRODUCTS), "query": query}

    pattern = re.compile(re.escape(query_lower), re.IGNORECASE)
    matches = [
        p for p in PRODUCTS
        if pattern.search(p["name"])
        or pattern.search(p["category"])
        or pattern.search(p["description"])
    ]
    return {"matches": matches, "total": len(matches), "query": query}


def get_product_count() -> int:
    """Return total number of products in the catalogue."""
    return len(PRODUCTS)


def get_search_count() -> int:
    """Return total number of searches performed this session."""
    return _search_count
