"""Data stores for the travel agent (tips, deals, structured user data).

Store logic and response helpers live here; @tool wrappers are in src.tools.
"""

from .tips_store import search_tips, format_tips_for_agent, get_destination_tips_response
from .structured_store import (
    get_user_profile_response,
    get_user_bookings_response,
    get_user_spending_summary_response,
    init_db as init_structured_db,
    resolve_user_from_session,
)
from .website_store import get_travel_deals_response

__all__ = [
    "search_tips",
    "format_tips_for_agent",
    "get_destination_tips_response",
    "get_travel_deals_response",
    "get_user_profile_response",
    "get_user_bookings_response",
    "get_user_spending_summary_response",
    "init_structured_db",
    "resolve_user_from_session",
]
