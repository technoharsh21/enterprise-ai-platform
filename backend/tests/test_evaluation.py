
import pytest

from app.services.evaluation import (
    mean_reciprocal_rank,
    precision_at_1,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)


@pytest.fixture
def retrieved_chunks():
    return [
        {
            "document_name": "handbook.pdf",
            "chunk_index": 2,
        },
        {
            "document_name": "handbook.pdf",
            "chunk_index": 5,
        },
        {
            "document_name": "handbook.pdf",
            "chunk_index": 7,
        },
        {
            "document_name": "handbook.pdf",
            "chunk_index": 4,
        },
        {
            "document_name": "handbook.pdf",
            "chunk_index": 21,
        },
    ]


def test_precision_at_k(retrieved_chunks):
    relevant = {
        ("handbook.pdf", 2),
        ("handbook.pdf", 4),
    }

    result = precision_at_k(retrieved_chunks, relevant, k=5)

    assert result == pytest.approx(0.4)


def test_recall_at_k(retrieved_chunks):
    relevant = {
        ("handbook.pdf", 2),
        ("handbook.pdf", 4),
    }

    result = recall_at_k(retrieved_chunks, relevant, k=5)

    assert result == pytest.approx(1.0)


def test_precision_at_k_with_no_relevant_chunks(retrieved_chunks):
    relevant = {
        ("handbook.pdf", 99),
    }

    result = precision_at_k(retrieved_chunks, relevant, k=5)

    assert result == 0.0


def test_recall_at_k_with_partial_retrieval(retrieved_chunks):
    relevant = {
        ("handbook.pdf", 2),
        ("handbook.pdf", 4),
        ("handbook.pdf", 99),
    }

    result = recall_at_k(retrieved_chunks, relevant, k=5)

    assert result == pytest.approx(2 / 3)


def test_recall_rejects_empty_relevant_chunks(retrieved_chunks):
    with pytest.raises(ValueError, match="relevant_chunks cannot be empty"):
        recall_at_k(retrieved_chunks, set(), k=5)


def test_metrics_reject_invalid_k(retrieved_chunks):
    relevant = {("handbook.pdf", 2)}

    with pytest.raises(ValueError, match="k must be greater than 0"):
        precision_at_k(retrieved_chunks, relevant, k=0)

    with pytest.raises(ValueError, match="k must be greater than 0"):
        recall_at_k(retrieved_chunks, relevant, k=0)


def test_precision_at_1_when_first_chunk_is_relevant(retrieved_chunks):
    relevant = {("handbook.pdf", 2)}

    result = precision_at_1(retrieved_chunks, relevant)

    assert result == 1.0


def test_precision_at_1_when_first_chunk_is_not_relevant(retrieved_chunks):
    relevant = {("handbook.pdf", 4)}

    result = precision_at_1(retrieved_chunks, relevant)

    assert result == 0.0


def test_reciprocal_rank_when_relevant_chunk_is_first(retrieved_chunks):
    relevant = {("handbook.pdf", 2)}

    result = reciprocal_rank(retrieved_chunks, relevant)

    assert result == 1.0


def test_reciprocal_rank_when_relevant_chunk_is_second(retrieved_chunks):
    relevant = {("handbook.pdf", 5)}

    result = reciprocal_rank(retrieved_chunks, relevant)

    assert result == pytest.approx(0.5)


def test_reciprocal_rank_when_relevant_chunk_is_missing(retrieved_chunks):
    relevant = {("handbook.pdf", 99)}

    result = reciprocal_rank(retrieved_chunks, relevant)

    assert result == 0.0


def test_mean_reciprocal_rank():
    evaluation_results = [
        {
            "retrieved_chunks": [
                {"document_name": "handbook.pdf", "chunk_index": 2},
                {"document_name": "handbook.pdf", "chunk_index": 5},
            ],
            "relevant_chunks": {("handbook.pdf", 2)},
        },
        {
            "retrieved_chunks": [
                {"document_name": "handbook.pdf", "chunk_index": 7},
                {"document_name": "handbook.pdf", "chunk_index": 4},
            ],
            "relevant_chunks": {("handbook.pdf", 4)},
        },
        {
            "retrieved_chunks": [
                {"document_name": "handbook.pdf", "chunk_index": 9},
            ],
            "relevant_chunks": {("handbook.pdf", 99)},
        },
    ]

    result = mean_reciprocal_rank(evaluation_results)

    # (1.0 + 0.5 + 0.0) / 3
    assert result == pytest.approx(0.5)


def test_mean_reciprocal_rank_rejects_empty_results():
    with pytest.raises(ValueError, match="evaluation_results cannot be empty"):
        mean_reciprocal_rank([])
