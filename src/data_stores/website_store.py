"""
Website data store: travel deals and promos from cached JSON.

Assignment category: Website data (cached/sample data as if from the web).
Data: JSON file(s) under data/deals/ (e.g. deals.json). Loaded at runtime;
no live scraping required.
"""

import json
from pathlib import Path
from typing import List, Optional

# Resolve project root and deals dir (same pattern as tips_store)
_THIS_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _THIS_DIR.parent.parent
_DEALS_DIR = _PROJECT_ROOT / "data" / "deals"

# In-memory cache of loaded deals
_deals_cache: Optional[List[dict]] = None


def _deals_dir() -> Path:
    """Return the path to data/deals/ (relative to project root)."""
    return _DEALS_DIR


def _load_deals() -> List[dict]:
    """Load travel deals from JSON file(s) in data/deals/. Returns a list of deal dicts."""
    global _deals_cache
    if _deals_cache is not None:
        return _deals_cache

    deals_dir = _deals_dir()
    if not deals_dir.is_dir():
        _deals_cache = []
        return _deals_cache

    all_deals: List[dict] = []
    for path in sorted(deals_dir.glob("*.json")):
        try:
            raw = path.read_text(encoding="utf-8", errors="replace")
            data = json.loads(raw)
            if isinstance(data, list):
                all_deals.extend(data)
            elif isinstance(data, dict):
                # Allow single object or {"deals": [...]}
                if "deals" in data:
                    all_deals.extend(data["deals"])
                else:
                    all_deals.append(data)
            else:
                continue
        except (json.JSONDecodeError, OSError):
            continue

    _deals_cache = all_deals
    return _deals_cache


def _deal_matches_route(deal: dict, route: str) -> bool:
    """Return True if deal's route matches the given route (case-insensitive, flexible)."""
    deal_route = (deal.get("route") or "").strip().upper().replace(" ", "")
    if not deal_route:
        return False
    route_clean = route.strip().upper().replace(" ", "").replace("-", "")
    # Match full route (e.g. JFKLAX or JFK-LAX)
    if route_clean in deal_route or deal_route in route_clean:
        return True
    # Match single airport (e.g. "LAX" matches JFK-LAX and LAX-SFO)
    if len(route_clean) <= 4 and (deal_route.startswith(route_clean) or deal_route.endswith(route_clean) or route_clean in deal_route):
        return True
    return False


def get_travel_deals_response(route: Optional[str] = None) -> str:
    """Return formatted travel deals for the agent.

    Args:
        route: Optional filter: "all" or None for all deals; or a route/airport
               (e.g. "JFK-LAX", "LAX", "all") to filter deals.

    Returns:
        Formatted string summary of deals for the agent to cite.
    """
    deals = _load_deals()
    if not deals:
        return "No travel deals are currently available. Check back later or ask for flight search."

    if route and str(route).strip().upper() != "ALL":
        deals = [d for d in deals if _deal_matches_route(d, str(route))]

    if not deals:
        return f"No travel deals found for route '{route}'. Use route 'all' to see all current deals."

    lines = ["Current travel deals:", ""]
    for i, d in enumerate(deals, 1):
        route_str = d.get("route", "N/A")
        title = d.get("title", "Deal")
        desc = d.get("description", "")
        discount = d.get("discount_percent")
        valid = d.get("valid_until", "")
        airlines = d.get("airlines", [])
        airline_str = ", ".join(airlines) if isinstance(airlines, list) else str(airlines)
        parts = [f"{i}. [{route_str}] {title}"]
        if desc:
            parts.append(f"   {desc}")
        if discount:
            parts.append(f"   Save {discount}%.")
        if valid:
            parts.append(f"   Valid until {valid}.")
        if airline_str:
            parts.append(f"   Airlines: {airline_str}.")
        lines.append("\n   ".join(parts))
        lines.append("")

    return "\n".join(lines).strip()
