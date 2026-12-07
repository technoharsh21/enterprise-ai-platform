
from typing import Any


def precision_at_k(
    retrieved_chunks: list[dict[str, Any]],
    relevant_chunks: set[tuple[str, int]],
    k: int,
) -> float:
    """
    Calculate Precision@K.

    Precision@K = relevant retrieved chunks / K
    """
    if k <= 0:
        raise ValueError("k must be greater than 0")

    top_chunks = retrieved_chunks[:k]

    relevant_retrieved = sum(
        1
        for chunk in top_chunks
        if (
            chunk["document_name"],
            chunk["chunk_index"],
        ) in relevant_chunks
    )

    return relevant_retrieved / k


def recall_at_k(
    retrieved_chunks: list[dict[str, Any]],
    relevant_chunks: set[tuple[str, int]],
    k: int,
) -> float:
    """
    Calculate Recall@K.

    Recall@K = relevant retrieved chunks / total relevant chunks
    """
    if k <= 0:
        raise ValueError("k must be greater than 0")

    if not relevant_chunks:
        raise ValueError("relevant_chunks cannot be empty")

    top_chunks = retrieved_chunks[:k]

    retrieved_relevant = {
        (
            chunk["document_name"],
            chunk["chunk_index"],
        )
        for chunk in top_chunks
    }

    matched_chunks = retrieved_relevant.intersection(relevant_chunks)

    return len(matched_chunks) / len(relevant_chunks)


def precision_at_1(
    retrieved_chunks: list[dict[str, Any]],
    relevant_chunks: set[tuple[str, int]],
) -> float:
    """
    Calculate Precision@1.

    Returns 1.0 if the first retrieved chunk is relevant,
    otherwise returns 0.0.
    """
    return precision_at_k(
        retrieved_chunks=retrieved_chunks,
        relevant_chunks=relevant_chunks,
        k=1,
    )


def reciprocal_rank(
    retrieved_chunks: list[dict[str, Any]],
    relevant_chunks: set[tuple[str, int]],
) -> float:
    """
    Calculate Reciprocal Rank.

    Reciprocal Rank = 1 / rank of the first relevant result.

    Returns 0.0 if no relevant result is found.
    """
    for rank, chunk in enumerate(retrieved_chunks, start=1):
        chunk_key = (
            chunk["document_name"],
            chunk["chunk_index"],
        )

        if chunk_key in relevant_chunks:
            return 1.0 / rank

    return 0.0


def mean_reciprocal_rank(
    evaluation_results: list[dict[str, Any]],
) -> float:
    """
    Calculate Mean Reciprocal Rank (MRR).

    MRR = average of reciprocal ranks across all questions.

    Each evaluation result must contain:
    - retrieved_chunks
    - relevant_chunks
    """
    if not evaluation_results:
        raise ValueError("evaluation_results cannot be empty")

    reciprocal_ranks = [
        reciprocal_rank(
            retrieved_chunks=result["retrieved_chunks"],
            relevant_chunks=result["relevant_chunks"],
        )
        for result in evaluation_results
    ]

    return sum(reciprocal_ranks) / len(reciprocal_ranks)
