
from unittest.mock import call, patch

import pytest

from app.services.multi_query_retrieval import multi_query_retrieve


def make_chunk(chunk_id, content):
    return {
        "chunk_id": chunk_id,
        "document_id": 1,
        "document_name": "employee-handbook.pdf",
        "chunk_index": chunk_id,
        "content": content,
        "similarity": 0.9,
    }


@patch("app.services.multi_query_retrieval.hybrid_search")
@patch("app.services.multi_query_retrieval.generate_queries")
def test_multi_query_retrieve_merges_and_deduplicates(
    mock_generate_queries,
    mock_hybrid_search,
):
    mock_generate_queries.return_value = [
        "employee leave policy",
        "employee PTO eligibility",
    ]

    mock_hybrid_search.side_effect = [
        [
            make_chunk(1, "Leave policy"),
            make_chunk(2, "PTO eligibility"),
        ],
        [
            make_chunk(2, "PTO eligibility"),
            make_chunk(3, "Leave entitlement"),
        ],
        [
            make_chunk(3, "Leave entitlement"),
            make_chunk(4, "Leave application"),
        ],
    ]

    results = multi_query_retrieve(
        db=None,
        question="What is the employee leave policy?",
        owner_id=1,
        candidate_top_k=10,
    )

    chunk_ids = [chunk["chunk_id"] for chunk in results]

    assert len(chunk_ids) == 4
    assert len(set(chunk_ids)) == 4


@patch("app.services.multi_query_retrieval.hybrid_search")
@patch("app.services.multi_query_retrieval.generate_queries")
def test_multi_query_retrieve_applies_rrf_ranking(
    mock_generate_queries,
    mock_hybrid_search,
):
    mock_generate_queries.return_value = [
        "query one",
    ]

    mock_hybrid_search.side_effect = [
        [
            make_chunk(1, "Chunk one"),
            make_chunk(2, "Chunk two"),
        ],
        [
            make_chunk(2, "Chunk two"),
            make_chunk(1, "Chunk one"),
        ],
    ]

    results = multi_query_retrieve(
        db=None,
        question="original question",
        owner_id=1,
        candidate_top_k=10,
    )

    # Both chunks appear at ranks 1 and 2.
    # Their combined RRF scores should be equal.
    assert results[0]["rrf_score"] == pytest.approx(
        results[1]["rrf_score"]
    )


@patch("app.services.multi_query_retrieval.hybrid_search")
@patch("app.services.multi_query_retrieval.generate_queries")
def test_multi_query_retrieve_respects_candidate_limit(
    mock_generate_queries,
    mock_hybrid_search,
):
    mock_generate_queries.return_value = [
        "query one",
    ]

    mock_hybrid_search.return_value = [
        make_chunk(1, "Chunk one"),
        make_chunk(2, "Chunk two"),
        make_chunk(3, "Chunk three"),
    ]

    results = multi_query_retrieve(
        db=None,
        question="original question",
        owner_id=1,
        candidate_top_k=2,
    )

    assert len(results) == 2


@patch("app.services.multi_query_retrieval.hybrid_search")
@patch("app.services.multi_query_retrieval.generate_queries")
def test_multi_query_retrieve_includes_original_question(
    mock_generate_queries,
    mock_hybrid_search,
):
    mock_generate_queries.return_value = [
        "rewritten query",
    ]

    mock_hybrid_search.return_value = []

    multi_query_retrieve(
        db=None,
        question="original question",
        owner_id=1,
    )

    assert mock_hybrid_search.call_args_list == [
        call(
            db=None,
            query="original question",
            owner_id=1,
            top_k=20,
        ),
        call(
            db=None,
            query="rewritten query",
            owner_id=1,
            top_k=20,
        ),
    ]


def test_multi_query_retrieve_rejects_empty_question():
    with pytest.raises(ValueError, match="Question cannot be empty"):
        multi_query_retrieve(
            db=None,
            question="   ",
            owner_id=1,
        )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"query_count": 0},
        {"per_query_top_k": 0},
        {"candidate_top_k": 0},
        {"rrf_k": 0},
    ],
)
def test_multi_query_retrieve_rejects_invalid_parameters(kwargs):
    with pytest.raises(ValueError):
        multi_query_retrieve(
            db=None,
            question="What is the leave policy?",
            owner_id=1,
            **kwargs,
        )
