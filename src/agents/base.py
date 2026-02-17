"""
Base agent factory for creating LangChain/LangGraph travel agents.

Follows the same multi-agent pattern as help_desk_system:
- AgentFactory: create LLM and agents by type
- Session-based conversation with memory (thread_id)
- Extend VALID_AGENT_TYPES and prompts/tools when adding new agents
"""

from typing import Optional, List, Dict, Any
from langchain_aws import ChatBedrock
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from src.config import config
from src.prompts import get_agent_prompt
from src.tools import get_tools_by_agent_type
from src.data_stores.memory_store import get_session_summary


# Valid agent types — add more here when you add new agents (e.g. "hotels", "cars")
VALID_AGENT_TYPES = ["travel"]


class AgentFactory:
    """
    Factory for creating and managing LangGraph agents.

    Uses agent-specific prompts and tools. Session (thread_id) is used
    for conversation memory.
    """

    _agent_cache: Dict[str, Any] = {}
    _memory: Optional[MemorySaver] = None

    @classmethod
    def _get_memory(cls) -> MemorySaver:
        """Single shared memory saver for all agents (per process)."""
        if cls._memory is None:
            cls._memory = MemorySaver()
        return cls._memory

    @classmethod
    def create_llm(
        cls,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> ChatBedrock:
        """Create a ChatBedrock LLM instance."""
        return ChatBedrock(
            client=config.get_bedrock_client(),
            model_id=config.bedrock_model_id,
            model_kwargs={
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
        )

    @classmethod
    def create_agent(cls, agent_type: str, use_cache: bool = False):
        """
        Create a LangGraph react agent for the specified agent type.

        Args:
            agent_type: One of VALID_AGENT_TYPES (e.g. "travel").
            use_cache: If True, reuse a cached agent instance.

        Returns:
            A LangGraph agent with prompt, tools, and memory.
        """
        agent_type = agent_type.lower().strip()
        if agent_type not in VALID_AGENT_TYPES:
            raise ValueError(
                f"Invalid agent type '{agent_type}'. "
                f"Must be one of: {', '.join(VALID_AGENT_TYPES)}"
            )

        if use_cache and agent_type in cls._agent_cache:
            return cls._agent_cache[agent_type]

        llm = cls.create_llm()
        tools = get_tools_by_agent_type(agent_type)
        system_prompt = get_agent_prompt(agent_type)
        memory = cls._get_memory()

        agent = create_react_agent(
            model=llm,
            tools=tools,
            prompt=system_prompt,
            checkpointer=memory,
        )

        if use_cache:
            cls._agent_cache[agent_type] = agent

        return agent

    @classmethod
    def clear_cache(cls) -> None:
        """Clear the agent cache."""
        cls._agent_cache.clear()

    @classmethod
    def get_response(
        cls,
        agent_type: str,
        message: str,
        session_id: str = "default",
        conversation_history: Optional[List[dict]] = None,
        use_cache: bool = True,
    ) -> str:
        """
        Get a response from the specified agent.

        Args:
            agent_type: One of VALID_AGENT_TYPES.
            message: The user's message.
            session_id: Thread ID for conversation memory.
            conversation_history: Optional list of {"role": "user"|"assistant", "content": "..."}.
            use_cache: Whether to reuse a cached agent.

        Returns:
            The agent's response text.
        """
        try:
            agent = cls.create_agent(agent_type, use_cache=use_cache)
        except ValueError as e:
            return f"Configuration error: {str(e)}"

        messages: List[BaseMessage] = _build_message_history(conversation_history)
        # Inject previous session summary if available, then session_id hint for tools
        session_summary = get_session_summary(session_id)
        session_hint_parts = []
        if session_summary:
            session_hint_parts.append(f"Previous session summary: {session_summary}.")
        session_hint_parts.append(
            f"session_id for this conversation is \"{session_id}\". "
            "Use this session_id when the user asks for 'my' profile, 'my' bookings, 'my' spending, "
            "or when storing/recalling facts with store_fact and recall_facts."
        )
        message_with_session = message + "\n\n[System: " + " ".join(session_hint_parts) + "]"
        messages.append(HumanMessage(content=message_with_session))

        config_dict = {"configurable": {"thread_id": session_id}}

        try:
            result = agent.invoke(
                {"messages": messages},
                config=config_dict,
            )
            if result and "messages" in result:
                for msg in reversed(result["messages"]):
                    if isinstance(msg, AIMessage) and msg.content:
                        return msg.content
            return "I apologize, but I couldn't generate a response. Please try again."
        except Exception as e:
            return _handle_agent_error(e)


def _build_message_history(
    conversation_history: Optional[List[dict]] = None,
) -> List[BaseMessage]:
    """Convert conversation history to LangChain message list."""
    messages: List[BaseMessage] = []
    if conversation_history:
        for msg in conversation_history:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if not content:
                continue
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "assistant":
                messages.append(AIMessage(content=content))
    return messages


def _handle_agent_error(error: Exception) -> str:
    """Return a user-friendly message for agent errors."""
    error_msg = str(error)
    if "Token has expired" in error_msg or "TokenRetrievalError" in error_msg:
        return (
            "I'm having trouble connecting to the service. "
            "Please try again in a moment (e.g. run: aws sso login --profile dev)."
        )
    if "ThrottlingException" in error_msg or "rate limit" in error_msg.lower():
        return (
            "The service is currently experiencing high demand. "
            "Please wait a moment and try again."
        )
    return (
        "I encountered an error while processing your request. "
        "Please try again or check your configuration."
    )


# Convenience functions for backward compatibility
def create_llm() -> ChatBedrock:
    """Create a ChatBedrock LLM instance."""
    return AgentFactory.create_llm()


def create_agent(agent_type: str):
    """Create a LangGraph agent for the given agent type."""
    return AgentFactory.create_agent(agent_type)


def get_agent_response(
    agent_type: str,
    message: str,
    session_id: str = "default",
    conversation_history: Optional[List[dict]] = None,
) -> str:
    """Get a response from the specified agent type."""
    return AgentFactory.get_response(
        agent_type=agent_type,
        message=message,
        session_id=session_id,
        conversation_history=conversation_history,
    )
