
import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk


DEFAULT_TOP_K = 5


def keyword_search(
    db: Session,
    query: str,
    owner_id: int,
    top_k: int = DEFAULT_TOP_K
) -> list[dict]:
    """
    Search document chunks using PostgreSQL full-text search.

    Uses OR-based matching to retrieve documents containing
    at least one meaningful query term.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero")

    # Extract words and remove punctuation.
    terms = re.findall(r"[a-zA-Z0-9]+", query.lower())

    if not terms:
        return []

    # Build an OR-based PostgreSQL tsquery.
    search_query_text = " | ".join(terms)

    search_vector = func.to_tsvector(
        "english",
        DocumentChunk.content
    )

    search_query = func.to_tsquery(
        "english",
        search_query_text
    )

    rank = func.ts_rank(
        search_vector,
        search_query
    ).label("rank")

    statement = (
        select(
            DocumentChunk,
            Document.original_filename,
            rank
        )
        .join(
            Document,
            DocumentChunk.document_id == Document.id
        )
        .where(
            Document.owner_id == owner_id,
            search_vector.op("@@")(search_query)
        )
        .order_by(rank.desc())
        .limit(top_k)
    )

    results = db.execute(statement).all()

    return [
        {
            "chunk_id": chunk.id,
            "document_id": chunk.document_id,
            "document_name": document_name,
            "chunk_index": chunk.chunk_index,
            "content": chunk.content,
            "keyword_score": float(score)
        }
        for chunk, document_name, score in results
    ]
