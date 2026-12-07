
import pytest

from app.services.hybrid_search import reciprocal_rank_fusion


def test_rrf_combines_rankings():
    semantic_results = [
        {"chunk_id": 1, "content": "A"},
        {"chunk_id": 2, "content": "B"},
    ]

    keyword_results = [
        {"chunk_id": 2, "content": "B"},
        {"chunk_id": 3, "content": "C"},
    ]

    results = reciprocal_rank_fusion(
        semantic_results,
        keyword_results,
        top_k=5
    )

    assert len(results) == 3
    assert results[0]["chunk_id"] == 2

    expected_score = (1 / 62) + (1 / 61)

    assert results[0]["rrf_score"] == pytest.approx(expected_score)


def test_rrf_respects_top_k():
    semantic_results = [
        {"chunk_id": 1},
        {"chunk_id": 2},
        {"chunk_id": 3},
    ]

    results = reciprocal_rank_fusion(
        semantic_results,
        [],
        top_k=2
    )

    assert len(results) == 2


def test_rrf_rejects_invalid_top_k():
    with pytest.raises(
        ValueError,
        match="top_k must be greater than zero"
    ):
        reciprocal_rank_fusion([], [], top_k=0)


def test_rrf_rejects_invalid_k():
    with pytest.raises(
        ValueError,
        match="k must be greater than zero"
    ):
        reciprocal_rank_fusion([], [], k=0)
