"""
Session summarization: summarize conversation turns and optionally store as a fact.

Uses the same Bedrock LLM as the agent for a short 1–3 sentence summary.
Falls back to a rule-based summary if the LLM call fails or messages are empty.
"""

from typing import List

from langchain_aws import ChatBedrock
from langchain_core.messages import HumanMessage, SystemMessage

from src.config import config
from src.data_stores.memory_store import store_fact


def summarize_conversation(messages: List[dict]) -> str:
    """
    Produce a short (1–3 sentence) summary of the conversation.

    Args:
        messages: List of {"role": "user"|"assistant", "content": "..."} turns.

    Returns:
        Summary string, or empty string if there are no messages.
        On LLM failure, returns a simple rule-based fallback summary.
    """
    if not messages:
        return ""

    # Build a compact transcript for the LLM
    lines = []
    for msg in messages:
        role = msg.get("role", "user")
        content = (msg.get("content") or "").strip()
        if not content:
            continue
        prefix = "User" if role == "user" else "Assistant"
        lines.append(f"{prefix}: {content[:500]}{'...' if len(content) > 500 else ''}")
    transcript = "\n".join(lines) if lines else ""
    if not transcript:
        return ""

    # Rule-based fallback (no extra LLM cost)
    def fallback_summary() -> str:
        n = len([m for m in messages if (m.get("content") or "").strip()])
        return f"Session with {n} message(s) about travel and bookings."

    try:
        llm = ChatBedrock(
            client=config.get_bedrock_client(),
            model_id=config.bedrock_model_id,
            model_kwargs={
                "temperature": 0.2,
                "max_tokens": 256,
            },
        )
        system_prompt = (
            "You are a summarizer. Given a travel-agent conversation transcript, "
            "write a brief summary in 1–3 sentences. Include: main topic (e.g. flights, "
            "bookings, preferences), any decisions or outcomes, and key user preferences "
            "if mentioned. Be concise and factual."
        )
        response = llm.invoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Conversation:\n\n{transcript}\n\nSummary:"),
            ]
        )
        summary = (response.content or "").strip()
        return summary if summary else fallback_summary()
    except Exception:
        return fallback_summary()


def summarize_and_store(session_id: str, messages: List[dict]) -> str:
    """
    Summarize the conversation and store the result as the session's last_session_summary.

    Overwrites any existing last_session_summary for this session.

    Args:
        session_id: Session identifier (same as used for store_fact/recall_facts).
        messages: List of {"role": "user"|"assistant", "content": "..."} turns.

    Returns:
        The result of store_fact (confirmation message), or a short message if
        no summary was produced (e.g. empty messages).
    """
    summary = summarize_conversation(messages)
    if not summary:
        return "No conversation to summarize; nothing stored."
    return store_fact(session_id, "last_session_summary", summary)
