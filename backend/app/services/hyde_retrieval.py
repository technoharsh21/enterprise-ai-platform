
import logging

from sqlalchemy.orm import Session

from app.services.embedding import generate_query_embedding
from app.services.hyde import generate_hypothetical_document
from app.services.semantic_search import semantic_search

logger = logging.getLogger(__name__)


def hyde_retrieve(
    db: Session,
    question: str,
    owner_id: int,
    top_k: int = 5,
) -> list[dict]:
    """
    Retrieve relevant document chunks using
    Hypothetical Document Embeddings (HyDE).
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero")

    original_question = question.strip()

    # Step 1: Generate a hypothetical document.
    hypothetical_document = generate_hypothetical_document(
        original_question
    )

    # Step 2: Generate an embedding for the hypothetical document.
    hypothetical_embedding = generate_query_embedding(
        hypothetical_document
    )

    # Step 3: Search actual documents using the hypothetical embedding.
    results = semantic_search(
        db=db,
        query=original_question,
        owner_id=owner_id,
        top_k=top_k,
        query_embedding=hypothetical_embedding,
    )

    logger.info(
        "HyDE retrieval completed | results=%s",
        len(results),
    )

    return results
