"""Travel Agent - A conversational AI for booking domestic flights."""

from .config import config
from .travel_agent import create_travel_agent, get_agent_response
from .tools import get_tools_by_agent_type, flight_tools, data_store_tools

# Backward compatibility: travel_tools = all tools for the travel agent
travel_tools = get_tools_by_agent_type("travel")

__all__ = [
    "config",
    "create_travel_agent",
    "get_agent_response",
    "get_tools_by_agent_type",
    "flight_tools",
    "data_store_tools",
    "travel_tools",
]
