
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.embedding import generate_query_embedding
from app.models.document_chunk import EMBEDDING_DIMENSIONS


DEFAULT_TOP_K = 5


def semantic_search(
    db: Session,
    query: str,
    owner_id: int,
    top_k: int = DEFAULT_TOP_K,
    query_embedding: list[float] | None = None,
) -> list[dict]:
    """
    Search the user's documents using vector similarity.

    An optional pre-generated query embedding can be supplied
    for retrieval techniques such as HyDE.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero")

    if query_embedding is None:
        query_embedding = generate_query_embedding(query)

    if len(query_embedding) != EMBEDDING_DIMENSIONS:
        raise ValueError(
            f"Expected {EMBEDDING_DIMENSIONS} dimensions, "
            f"received {len(query_embedding)}"
        )

    distance = DocumentChunk.embedding.cosine_distance(
        query_embedding
    ).label("distance")

    statement = (
        select(DocumentChunk, Document.original_filename, distance)
        .join(
            Document,
            DocumentChunk.document_id == Document.id
        )
        .where(
            Document.owner_id == owner_id,
            DocumentChunk.embedding.is_not(None)
        )
        .order_by(distance.asc())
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
            "distance": float(distance_value),
            "similarity": 1.0 - float(distance_value)
        }
        for chunk, document_name, distance_value in results
    ]
