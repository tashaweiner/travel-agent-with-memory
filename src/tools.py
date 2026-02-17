"""
LangChain tools for the travel agent.

Single place for all agent tools: flight search, destination tips,
user profile and bookings. Store logic lives in amadeus_service and data_stores;
this module defines the @tool wrappers and get_tools_by_agent_type.
"""

from datetime import datetime
from typing import Optional

from langchain_core.tools import tool

from .amadeus_service import get_amadeus_service
from .data_stores.tips_store import get_destination_tips_response
from .data_stores.structured_store import (
    get_user_profile_response,
    get_user_bookings_response,
    get_user_spending_summary_response,
)
from .data_stores.website_store import get_travel_deals_response
from .data_stores.memory_store import store_fact as _store_fact, recall_facts as _recall_facts


# --- Flight tools ---


@tool
def search_flights(
    origin: str,
    destination: str,
    date: str,
    adults: int = 1,
) -> str:
    """Search for direct domestic flights between two US airports.

    Use this tool when the user wants to find available flights.
    Returns a formatted list of flight options with prices.

    Args:
        origin: Origin airport IATA code (e.g., 'JFK' for New York,
                'LAX' for Los Angeles, 'ORD' for Chicago)
        destination: Destination airport IATA code (e.g., 'SFO' for
                     San Francisco, 'MIA' for Miami)
        date: Departure date in YYYY-MM-DD format (e.g., '2026-03-15')
        adults: Number of adult passengers (default: 1)

    Returns:
        str: Formatted list of available flights with airlines, times,
             durations, and prices. If no flights are found, returns
             an appropriate message.

    Example:
        search_flights(origin='JFK', destination='LAX', date='2026-03-15')
    """
    try:
        amadeus_service = get_amadeus_service()
        results = amadeus_service.search_flights(
            origin=origin,
            destination=destination,
            date=date,
            adults=adults,
            non_stop=True,
        )
        return amadeus_service.format_flight_results(results)
    except ValueError as e:
        return f"Configuration error: {str(e)}"
    except Exception as e:
        return f"Error searching for flights: {str(e)}"


@tool
def get_flight_details(flight_number: int) -> str:
    """Get detailed information about a specific flight from the last search.

    Use this tool when the user wants more details about a particular flight
    option from the search results. The flight number corresponds to the
    numbered list from the search results.

    Args:
        flight_number: The flight option number from the search results
                       (1, 2, 3, etc.)

    Returns:
        str: Detailed flight information or error message if not found.

    Note:
        This tool requires a previous flight search to have been performed.
        The flight numbers correspond to the options shown in the search results.
    """
    try:
        get_amadeus_service()
        return (
            f"To get details for flight {flight_number}, please first perform "
            "a flight search using the search_flights tool. The search results "
            "will include all available details for each flight option."
        )
    except Exception as e:
        return f"Error retrieving flight details: {str(e)}"


@tool
def get_current_date() -> str:
    """Get the current date for reference when booking flights.

    Use this tool when you need to know today's date to help the user
    plan their travel dates or validate that requested dates are in the future.

    Returns:
        str: Current date in YYYY-MM-DD format along with the day of week.
    """
    today = datetime.now()
    return (
        f"Today is {today.strftime('%A, %B %d, %Y')} "
        f"(formatted as: {today.strftime('%Y-%m-%d')})"
    )


# --- Data store tools (tips, user profile, bookings) ---


@tool
def search_destination_tips(query: str) -> str:
    """Search destination and travel tips by airport, destination, or topic.

    Use this tool when the user asks for tips or information about an airport
    (e.g. JFK, LAX, ORD), a destination, or an airline (e.g. United).
    Returns relevant tips from the tips store.

    Args:
        query: Search query (e.g. "tips for JFK", "tips for LAX", "United tips").

    Returns:
        str: Formatted tips matching the query, or a message if none found.
    """
    return get_destination_tips_response(query)


@tool
def get_user_profile(
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> str:
    """Get a user's profile (name, preferred airports, cabin class, loyalty tier).

    Use when the user asks for their profile, preferences, or to 'know' the user.
    For 'my profile' or 'my preferences', pass the session_id from the conversation context.
    You can also pass user_id if the user has been identified.

    Args:
        user_id: Optional user identifier. If omitted, use session_id to resolve the user.
        session_id: Optional session identifier for the current conversation; use to
            recognize returning users when they ask for 'my' profile.

    Returns:
        Formatted profile text or an error message if user not found.
    """
    return get_user_profile_response(user_id=user_id, session_id=session_id)


@tool
def get_user_bookings(
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> str:
    """Get a user's past bookings (origin, destination, date, amount).

    Use when the user asks for their bookings, past trips, or flight history.
    For 'my bookings' or 'my trips', pass the session_id from the conversation context.

    Args:
        user_id: Optional user identifier. If omitted, use session_id to resolve the user.
        session_id: Optional session identifier for the current conversation.

    Returns:
        Formatted list of bookings or an error message if user not found.
    """
    return get_user_bookings_response(user_id=user_id, session_id=session_id)


@tool
def get_user_spending_summary(
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> str:
    """Get a user's spending summary (total amount and number of bookings).

    Use when the user asks for their spending, how much they've spent, or a summary of bookings.
    For 'my spending' or 'how much have I spent', pass the session_id from the conversation context.

    Args:
        user_id: Optional user identifier. If omitted, use session_id to resolve the user.
        session_id: Optional session identifier for the current conversation.

    Returns:
        Formatted spending summary or an error message if user not found.
    """
    return get_user_spending_summary_response(user_id=user_id, session_id=session_id)


@tool
def get_travel_deals(route: Optional[str] = None) -> str:
    """Get current travel deals and promos (from cached website-style data).

    Use when the user asks for deals, promotions, special offers, or what's on sale.
    Returns a short summary of travel deals the agent can cite.

    Args:
        route: Optional filter. Use 'all' or omit for all deals; or specify a route
               or airport (e.g. 'JFK-LAX', 'LAX', 'SFO') to filter deals.

    Returns:
        str: Formatted list of current travel deals, or a message if none found.
    """
    return get_travel_deals_response(route=route)


# --- Memory layer tools ---


@tool
def store_fact(session_id: str, key: str, content: str) -> str:
    """Store or update a fact for the current conversation session (e.g. preferred airport, trip dates).

    Use when the user shares a preference or fact you should remember for this session.
    Pass the session_id from the conversation context. Key should be a short label (e.g. preferred_airport, trip_dates).

    Args:
        session_id: Session identifier for this conversation (from context).
        key: Fact type or label (e.g. 'preferred_airport', 'trip_dates', 'destination').
        content: The fact value to store.

    Returns:
        str: Confirmation message or error.
    """
    return _store_fact(session_id=session_id, key=key, content=content)


@tool
def recall_facts(session_id: str) -> str:
    """Recall all facts previously stored for this conversation session.

    Use when you need to remember what was stored earlier (e.g. user preferences, trip details).
    Pass the session_id from the conversation context.

    Args:
        session_id: Session identifier for this conversation (from context).

    Returns:
        str: Formatted list of stored facts for the session, or a message if none.
    """
    return _recall_facts(session_id=session_id)


# --- Data store registry and tool lists ---

DATA_STORE_REGISTRY = [
    ("tips", [search_destination_tips]),
    ("deals", [get_travel_deals]),
    ("structured", [
        get_user_profile,
        get_user_bookings,
        get_user_spending_summary,
    ]),
    ("memory", [store_fact, recall_facts]),
]

flight_tools = [
    search_flights,
    get_flight_details,
    get_current_date,
]

data_store_tools = [tool for _name, tools in DATA_STORE_REGISTRY for tool in tools]


def get_tools_by_agent_type(agent_type: str) -> list:
    """Return the list of tools for the given agent type.

    Extend when adding new agents (e.g. hotel_tools for "hotels").
    """
    if agent_type == "travel":
        return flight_tools + data_store_tools
    return flight_tools
