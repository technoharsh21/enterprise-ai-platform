import logging

from sentence_transformers import CrossEncoder


logger = logging.getLogger(__name__)

MODEL_NAME = "BAAI/bge-reranker-base"
DEFAULT_BATCH_SIZE = 16

_reranker_model = None


def get_reranker_model() -> CrossEncoder:
    """Load the Cross-Encoder model once and reuse it."""

    global _reranker_model

    if _reranker_model is None:
        logger.info("Loading reranker model: %s", MODEL_NAME)

        _reranker_model = CrossEncoder(
            MODEL_NAME,
            max_length=512,
        )

        logger.info("Reranker model loaded successfully")

    return _reranker_model


def rerank_documents(
    query: str,
    documents: list[dict],
    top_k: int = 5,
) -> list[dict]:
    """
    Rerank retrieved document chunks using a Cross-Encoder.

    Each document must contain a 'content' field.
    Returns the highest-scoring documents first.
    """

    if not query or not query.strip():
        raise ValueError("Reranking query cannot be empty")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero")

    if not documents:
        return []

    model = get_reranker_model()

    # Create query-document pairs for the Cross-Encoder.
    pairs = [
        (query, document["content"])
        for document in documents
    ]

    # Calculate relevance scores.
    scores = model.predict(
        pairs,
        batch_size=DEFAULT_BATCH_SIZE,
        show_progress_bar=False,
    )

    # Attach scores without modifying the original documents.
    reranked_documents = []

    for document, score in zip(documents, scores):
        reranked_documents.append({
            **document,
            "rerank_score": float(score),
        })

    # Sort by relevance score, highest first.
    reranked_documents.sort(
        key=lambda document: document["rerank_score"],
        reverse=True,
    )

    logger.info(
        "Reranking completed | candidates=%s | selected=%s",
        len(documents),
        min(top_k, len(documents)),
    )

    return reranked_documents[:top_k]
