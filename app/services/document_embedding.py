
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.embedding import generate_embeddings


def embed_document(
    db: Session,
    document: Document,
    batch_size: int = 32
) -> dict:
    """
    Generate and persist embeddings for all chunks of a document.
    """

    if document.status != "processed":
        raise ValueError(
            "Document must be processed before generating embeddings"
        )

    statement = (
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document.id)
        .order_by(DocumentChunk.chunk_index)
    )

    chunks = db.scalars(statement).all()

    if not chunks:
        raise ValueError(
            "Document has no chunks. Chunk the document first."
        )

    texts = [chunk.content for chunk in chunks]

    embeddings = generate_embeddings(
        texts=texts,
        batch_size=batch_size
    )

    try:
        for chunk, embedding in zip(chunks, embeddings):
            chunk.embedding = embedding

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "document_id": document.id,
        "total_chunks": len(chunks),
        "embedded_chunks": len(embeddings),
        "model": "BAAI/bge-small-en-v1.5",
        "dimensions": 384
    }
