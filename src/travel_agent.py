"""
Legacy entry point for the travel agent.

Prefer using src.agents.TravelAgent or src.agents.AgentFactory
for the multi-agent structure. This module is kept for backward
compatibility and delegates to the agents layer.
"""

from typing import Any

from src.agents.base import AgentFactory


def create_travel_agent() -> Any:
    """Create the travel agent (delegates to AgentFactory)."""
    return AgentFactory.create_agent("travel")


def get_agent_response(agent: Any, user_input: str, session_id: str = "default") -> str:
    """Get a response from the travel agent (ignores agent instance, uses factory)."""
    return AgentFactory.get_response(
        agent_type="travel",
        message=user_input,
        session_id=session_id,
    )
