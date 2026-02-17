# Super Travel Agent Part Two

A session-aware travel agent with flight search, destination tips, user profiles and bookings, travel deals, and a memory layer (episodic conversation + semantic facts and session summarization).

## Architecture and pipeline

The pipeline runs: **User → CLI (`main.py`) → Travel Agent (LangGraph) → Tools → Data stores.** The agent also uses in-memory conversation (MemorySaver) per session.

**Data stores:**

- **tips_store** — Destination and travel tips (keyword + optional vector search).
- **website_store** — Cached travel deals and promos.
- **structured_store** — User profiles, bookings, spending (`data/bookings.db`); session_id maps to user.
- **memory_store** — Semantic facts and session summary (`data/memory.db`); tools `store_fact` / `recall_facts`; previous session summary is injected at turn start.

**Memory:** Episodic (conversation) lives in LangGraph MemorySaver (in-memory, per session). Semantic (facts and session summary) lives in SQLite `memory_entries` in `data/memory.db`. On exit, the CLI summarizes the conversation and stores it as `last_session_summary`; on the next run, that summary is injected into context so the agent remembers across restarts.

A full diagram (full pipeline, all stores, episodic vs semantic, retrieval and summarization) and a written explanation are in **[docs/architecture.md](docs/architecture.md)**.

## Task

TODO - What is the problem? And where is the challenge?

## Description

TODO - How have you solved the problem?

## Installation

TODO - How to install your project? npm install? make? make re?

## Usage

TODO - How does it work?
```
./my_project argument1 argument2
```

### The Core Team


<span><i>Made at <a href='https://qwasar.io'>Qwasar SV -- Software Engineering School</a></i></span>
<span><img alt='Qwasar SV -- Software Engineering School's Logo' src='https://storage.googleapis.com/qwasar-public/qwasar-logo_50x50.png' width='20px' /></span>
