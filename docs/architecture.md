# Super Travel Agent — Architecture & Memory Layer

This document describes the full pipeline, all data stores, and the memory layer (episodic vs semantic, session summarization, and retrieval).

## Full pipeline and data stores

The agent is driven by the CLI (`main.py`). User input goes to the Travel Agent (LangGraph). The agent uses **tools** that read and write from four data stores, plus **in-memory conversation** (MemorySaver).

```mermaid
flowchart TB
    User[User]
    CLI[main.py CLI]
    Agent[TravelAgent / LangGraph]
    Tools[Tools]
    subgraph stores [Data stores]
        TipsStore[tips_store]
        DealsStore[website_store deals]
        StructuredStore[structured_store\nbookings.db]
        MemoryStore[memory_store\nmemory.db]
    end
    MemorySaver[MemorySaver\nin-memory conversation]

    User --> CLI
    CLI --> Agent
    Agent --> Tools
    Agent --> MemorySaver
    Tools --> TipsStore
    Tools --> DealsStore
    Tools --> StructuredStore
    Tools --> MemoryStore
```

- **tips_store** — Destination and travel tips (keyword + optional vector search).
- **website_store** — Cached travel deals and promos.
- **structured_store** — User profiles, bookings, spending (SQLite `data/bookings.db`); session_id maps to user for “my profile”, “my bookings”.
- **memory_store** — Semantic facts and session summary (SQLite `data/memory.db`); tools: `store_fact`, `recall_facts`; key `last_session_summary` holds the previous session summary.
- **MemorySaver** — LangGraph checkpointer; in-memory only, per `thread_id` (= session_id).

## Memory: episodic vs semantic

| Memory type   | Where it lives                    | Scope                          |
|---------------|-----------------------------------|--------------------------------|
| **Episodic**  | LangGraph `MemorySaver` (base.py) | Per `thread_id` (= session_id), in-memory only |
| **Semantic**  | SQLite `memory_entries` (memory.db) | Per session_id, persistent     |

- **Episodic** = conversation history (what was said, when). Used for the current session only; not persisted as raw logs.
- **Semantic** = facts and session summary (what we know). Stored in `memory_entries` (session_id, key, content). The session summary is stored as a fact with key `last_session_summary` (no extra table).

**Why this split:** Conversation is kept in memory for the active session; only a short summary is persisted at session end. Preferences and “what we know” live in semantic storage. This keeps the design simple and matches the “summarized persistence” requirement.

## Integration

1. **Every turn**
   - LangGraph loads and saves conversation for `thread_id` (MemorySaver).
   - The agent can call `store_fact` / `recall_facts` with `session_id`; these read/write `memory_entries` in memory.db.
   - At turn start, `get_session_summary(session_id)` is called; if present, it is injected into context as “Previous session summary: …” so the agent remembers across restarts.

2. **Session end (quit / exit / Ctrl+C)**
   - The CLI keeps a conversation buffer (user and assistant turns). On exit, it runs the summarization helper on that buffer and then `memory_store.store_fact(session_id, "last_session_summary", summary)` (overwriting the previous summary for that session).

3. **Retrieval at turn start**
   - `get_response` calls `get_session_summary(session_id)` and, if non-empty, prepends “Previous session summary: {summary}” to the system/session hint so the agent sees it every turn without changing tool contracts.

```mermaid
flowchart LR
    subgraph retrieval [Retrieval at turn start]
        A[get_response called]
        B[recall_facts session_id]
        C[get_session_summary session_id]
        D[Inject summary into context]
        A --> B
        A --> C
        B --> D
        C --> D
    end
```

## Multi-agent, same conversation

All agents use the same `AgentFactory` and thus the same `MemorySaver`. If you use the same `session_id` for different agent types (e.g. future “hotels” or “cars” agents), they share the same thread and the same semantic facts in memory.db. One continuous conversation, one session_id.

## Scalability and management

- **Current scope:** No pruning or advanced retrieval. Facts are per session; session summary is one fact per session (overwritten on exit).
- **Later:** Pruning (e.g. cap facts per session or TTL) and retrieval (e.g. semantic search over facts) can be added; external memory services (e.g. Mem0, Zep) can be evaluated when needed.

## Sequence (high level)

```mermaid
sequenceDiagram
    participant User
    participant CLI as main.py
    participant Agent as TravelAgent
    participant MemSaver as MemorySaver
    participant Facts as memory_entries DB
    User->>CLI: message
    CLI->>Agent: get_response(msg, session_id)
    Agent->>MemSaver: load conversation for thread_id
    Agent->>Facts: recall_facts(session_id) if needed
    Agent->>Agent: run tools store_fact / recall_facts
    Agent->>MemSaver: save new turn
    Agent->>CLI: response
    CLI->>User: response
    Note over CLI: On quit/exit
    CLI->>CLI: summarize conversation buffer
    CLI->>Facts: store_fact last_session_summary
```

---

For setup, usage, and installation, see the [main README](../README.md).
