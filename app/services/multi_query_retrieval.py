
import logging

from sqlalchemy.orm import Session

from app.services.hybrid_search import hybrid_search
from app.services.multi_query import generate_queries


logger = logging.getLogger(__name__)

DEFAULT_QUERY_COUNT = 3
DEFAULT_PER_QUERY_TOP_K = 20
DEFAULT_CANDIDATE_TOP_K = 20
DEFAULT_RRF_K = 60


def multi_query_retrieve(
    db: Session,
    question: str,
    owner_id: int,
    query_count: int = DEFAULT_QUERY_COUNT,
    per_query_top_k: int = DEFAULT_PER_QUERY_TOP_K,
    candidate_top_k: int = DEFAULT_CANDIDATE_TOP_K,
    rrf_k: int = DEFAULT_RRF_K,
) -> list[dict]:
    """Retrieve and merge document chunks using multi-query RRF."""

    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    if query_count <= 0:
        raise ValueError("query_count must be greater than zero")

    if per_query_top_k <= 0 or candidate_top_k <= 0:
        raise ValueError("Retrieval limits must be greater than zero")

    if rrf_k <= 0:
        raise ValueError("rrf_k must be greater than zero")

    queries = generate_queries(
        question=question,
        query_count=query_count,
    )

    # Include the original question to preserve its retrieval perspective.
    all_queries = list(dict.fromkeys([question.strip(), *queries]))

    logger.info(
        "Multi-query retrieval started | queries=%s",
        len(all_queries),
    )

    fused_results = {}

    for query in all_queries:
        results = hybrid_search(
            db=db,
            query=query,
            owner_id=owner_id,
            top_k=per_query_top_k,
        )

        for rank, chunk in enumerate(results, start=1):
            chunk_id = chunk["chunk_id"]

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    **chunk,
                    "rrf_score": 0.0,
                }

            fused_results[chunk_id]["rrf_score"] += (
                1.0 / (rrf_k + rank)
            )

    ranked_results = sorted(
        fused_results.values(),
        key=lambda item: item["rrf_score"],
        reverse=True,
    )

    logger.info(
        "Multi-query retrieval completed | unique_chunks=%s",
        len(ranked_results),
    )

    return ranked_results[:candidate_top_k]
