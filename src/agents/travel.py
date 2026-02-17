"""
Travel agent for flight search and booking.

Handles domestic US flight search, flight details, and booking flow.
You can add more agents later (e.g. hotels, cars) following this pattern.
"""

from typing import Optional, List

from src.agents.base import get_agent_response


class TravelAgent:
    """
    Agent for travel and flight booking.

    Handles flight search, details, and booking. Uses the shared
    AgentFactory under the hood.
    """

    AGENT_TYPE = "travel"

    @classmethod
    def get_response(
        cls,
        message: str,
        session_id: str = "default",
        conversation_history: Optional[List[dict]] = None,
    ) -> str:
        """
        Get a response from the travel agent.

        Args:
            message: The user's message.
            session_id: Session ID for conversation memory.
            conversation_history: Optional previous messages.

        Returns:
            The agent's response text.
        """
        return get_agent_response(
            agent_type=cls.AGENT_TYPE,
            message=message,
            session_id=session_id,
            conversation_history=conversation_history,
        )
