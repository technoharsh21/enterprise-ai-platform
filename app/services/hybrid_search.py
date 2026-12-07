
from app.services.keyword_search import keyword_search
from app.services.semantic_search import semantic_search


DEFAULT_TOP_K = 5
RRF_K = 60


def reciprocal_rank_fusion(
    semantic_results: list[dict],
    keyword_results: list[dict],
    top_k: int = DEFAULT_TOP_K,
    k: int = RRF_K
) -> list[dict]:
    """
    Combine semantic and keyword rankings using Reciprocal Rank Fusion.
    """

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero")

    if k <= 0:
        raise ValueError("k must be greater than zero")

    fused_results = {}

    for results in (semantic_results, keyword_results):
        for rank, result in enumerate(results, start=1):
            chunk_id = result["chunk_id"]

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    **result,
                    "rrf_score": 0.0
                }

            fused_results[chunk_id]["rrf_score"] += (
                1.0 / (k + rank)
            )

    ranked_results = sorted(
        fused_results.values(),
        key=lambda result: result["rrf_score"],
        reverse=True
    )

    return ranked_results[:top_k]


def hybrid_search(
    db,
    query: str,
    owner_id: int,
    top_k: int = DEFAULT_TOP_K
) -> list[dict]:
    """
    Retrieve results using semantic and keyword search,
    then combine rankings using RRF.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero")

    semantic_results = semantic_search(
        db=db,
        query=query,
        owner_id=owner_id,
        top_k=top_k
    )

    keyword_results = keyword_search(
        db=db,
        query=query,
        owner_id=owner_id,
        top_k=top_k
    )

    return reciprocal_rank_fusion(
        semantic_results=semantic_results,
        keyword_results=keyword_results,
        top_k=top_k
    )
