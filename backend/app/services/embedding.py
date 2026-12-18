
from functools import lru_cache

from sentence_transformers import SentenceTransformer

from app.models.document_chunk import EMBEDDING_DIMENSIONS


MODEL_NAME = "BAAI/bge-small-en-v1.5"
BATCH_SIZE = 32

QUERY_INSTRUCTION = (
    "Represent this sentence for searching relevant passages: "
)


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    """Load the embedding model once and reuse it."""
    return SentenceTransformer(MODEL_NAME, device="cpu")


def generate_embedding(text: str) -> list[float]:
    """Generate an embedding for a single document text."""
    if not text or not text.strip():
        raise ValueError("Text cannot be empty")

    model = get_embedding_model()

    embedding = model.encode(
        text,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    if len(embedding) != EMBEDDING_DIMENSIONS:
        raise ValueError(
            f"Expected {EMBEDDING_DIMENSIONS} dimensions, "
            f"received {len(embedding)}"
        )

    return embedding.tolist()


def generate_query_embedding(query: str) -> list[float]:
    """Generate an instruction-prefixed embedding for a search query."""
    if not query or not query.strip():
        raise ValueError("Search query cannot be empty")

    instructed_query = QUERY_INSTRUCTION + query.strip()

    model = get_embedding_model()

    embedding = model.encode(
        instructed_query,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    if len(embedding) != EMBEDDING_DIMENSIONS:
        raise ValueError(
            f"Expected {EMBEDDING_DIMENSIONS} dimensions, "
            f"received {len(embedding)}"
        )

    return embedding.tolist()


def generate_embeddings(
    texts: list[str],
    batch_size: int = BATCH_SIZE
) -> list[list[float]]:
    """Generate embeddings for multiple document texts in batches."""
    if not texts:
        return []

    if batch_size <= 0:
        raise ValueError("Batch size must be greater than zero")

    if any(not text or not text.strip() for text in texts):
        raise ValueError("All texts must be non-empty")

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False
    )

    if embeddings.shape != (len(texts), EMBEDDING_DIMENSIONS):
        raise ValueError(
            "Unexpected embedding dimensions: "
            f"{embeddings.shape}"
        )

    return embeddings.tolist()
