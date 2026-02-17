"""Tips store: unstructured destination and travel tips with keyword + vector search.

Assignment category: Unstructured data store.
Data: text files under data/tips/ (e.g. jfk_tips.txt, lax_tips.txt).
"""

import re
from pathlib import Path
from typing import List, Optional

from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore

# Optional vector store and embeddings; keyword search always available
_vector_store: Optional[VectorStore] = None
_documents: List[Document] = []


def _tips_dir() -> Path:
    """Return the path to data/tips/ (relative to project root)."""
    # src/data_stores/tips_store.py -> project root = parent.parent.parent
    root = Path(__file__).resolve().parent.parent.parent
    return root / "data" / "tips"


def _load_documents() -> List[Document]:
    """Load .txt and .md files from data/tips/ into LangChain Documents."""
    tips_dir = _tips_dir()
    if not tips_dir.is_dir():
        return []

    docs: List[Document] = []
    for path in sorted(tips_dir.iterdir()):
        if path.suffix.lower() not in (".txt", ".md"):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace").strip()
            if not text:
                continue
            # Use filename (e.g. jfk_tips) as a source hint for the agent
            metadata = {"source": path.name, "path": str(path)}
            docs.append(Document(page_content=text, metadata=metadata))
        except OSError:
            continue
    return docs


def _ensure_loaded() -> None:
    """Load documents and build vector store if not already done."""
    global _documents, _vector_store
    if _documents:
        return

    _documents = _load_documents()
    if not _documents:
        return

    # Build vector store for semantic search (optional; may fail if AWS/embeddings unavailable)
    try:
        from langchain_aws import BedrockEmbeddings
        from langchain_community.vectorstores import InMemoryVectorStore

        from src.config import config

        embeddings = BedrockEmbeddings(
            credentials_profile_name=config.aws_profile,
            region_name=config.aws_region,
            model_id="amazon.titan-embed-text-v1",
        )
        _vector_store = InMemoryVectorStore.from_documents(_documents, embeddings)
    except Exception:
        _vector_store = None


def _keyword_search(query: str, documents: List[Document], max_results: int = 5) -> List[Document]:
    """Return documents that contain any of the query words (case-insensitive)."""
    if not query or not documents:
        return []

    # Normalize: split on non-alphanumeric, keep tokens
    words = [w.lower() for w in re.findall(r"\w+", query) if len(w) > 1]
    if not words:
        return documents[:max_results]

    scored: List[tuple] = []
    for doc in documents:
        content_lower = doc.page_content.lower()
        matches = sum(1 for w in words if w in content_lower)
        if matches > 0:
            scored.append((doc, matches))

    # Sort by number of matching terms, then take top max_results
    scored.sort(key=lambda x: -x[1])
    return [doc for doc, _ in scored[:max_results]]


def _vector_search(query: str, k: int = 5) -> List[Document]:
    """Return documents most similar to the query via vector store."""
    if not _vector_store or not query.strip():
        return []
    return _vector_store.similarity_search(query.strip(), k=k)


def search_tips(query: str, use_vector: bool = True, max_results: int = 6) -> List[Document]:
    """Search destination and travel tips by keyword and optionally by vector similarity.

    Args:
        query: Search query (e.g. "JFK tips", "tips for LAX", "United").
        use_vector: If True and vector store is available, run semantic search too.
        max_results: Maximum number of unique documents to return.

    Returns:
        List of Document with page_content and metadata (source, path).
    """
    _ensure_loaded()
    if not _documents:
        return []

    seen_content: set = set()
    result: List[Document] = []

    # Keyword search first
    for doc in _keyword_search(query, _documents, max_results=max_results):
        key = (doc.page_content[:200], doc.metadata.get("source", ""))
        if key not in seen_content:
            seen_content.add(key)
            result.append(doc)

    # Add vector results if available and we want them
    if use_vector and _vector_store and query.strip():
        for doc in _vector_search(query, k=max_results):
            key = (doc.page_content[:200], doc.metadata.get("source", ""))
            if key not in seen_content:
                seen_content.add(key)
                result.append(doc)

    return result[:max_results]


def format_tips_for_agent(docs: List[Document]) -> str:
    """Format search results as a single string for the agent."""
    if not docs:
        return "No destination tips found for that query."
    lines = []
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source", "unknown")
        lines.append(f"[{i}] (Source: {source})\n{doc.page_content.strip()}")
    return "\n\n---\n\n".join(lines)


def get_destination_tips_response(query: str) -> str:
    """Run search and return formatted tips string for the agent. Used by tools.py."""
    docs = search_tips(query, use_vector=True, max_results=6)
    return format_tips_for_agent(docs)
