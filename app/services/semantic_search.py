
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.embedding import generate_query_embedding


DEFAULT_TOP_K = 5


def semantic_search(
    db: Session,
    query: str,
    owner_id: int,
    top_k: int = DEFAULT_TOP_K
) -> list[dict]:
    """
    Search the user's documents using vector similarity.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero")

    # Convert the user's question into a query embedding.
    query_embedding = generate_query_embedding(query)

    # Calculate cosine distance between the query and stored embeddings.
    distance = DocumentChunk.embedding.cosine_distance(
        query_embedding
    ).label("distance")

    # Search only documents belonging to the authenticated user.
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
