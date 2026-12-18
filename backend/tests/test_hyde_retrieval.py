
from unittest.mock import patch

import pytest

from app.services.hyde_retrieval import hyde_retrieve


@patch("app.services.hyde_retrieval.semantic_search")
@patch("app.services.hyde_retrieval.generate_query_embedding")
@patch("app.services.hyde_retrieval.generate_hypothetical_document")
def test_hyde_retrieval_flow(
    mock_hyde,
    mock_embedding,
    mock_search,
):
    question = "How should employees report security incidents?"
    hypothetical_document = (
        "Employees must report security incidents "
        "to the security team immediately."
    )
    embedding = [0.1] * 384
    expected_results = [{"chunk_id": 1, "content": "Real document content"}]

    mock_hyde.return_value = hypothetical_document
    mock_embedding.return_value = embedding
    mock_search.return_value = expected_results

    results = hyde_retrieve(
        db="mock_db",
        question=question,
        owner_id=1,
        top_k=5,
    )

    assert results == expected_results

    mock_hyde.assert_called_once_with(question)
    mock_embedding.assert_called_once_with(hypothetical_document)

    mock_search.assert_called_once_with(
        db="mock_db",
        query=question,
        owner_id=1,
        top_k=5,
        query_embedding=embedding,
    )


def test_hyde_rejects_empty_question():
    with pytest.raises(ValueError, match="Question cannot be empty"):
        hyde_retrieve(
            db=None,
            question="",
            owner_id=1,
        )


def test_hyde_rejects_whitespace_question():
    with pytest.raises(ValueError, match="Question cannot be empty"):
        hyde_retrieve(
            db=None,
            question="   ",
            owner_id=1,
        )


def test_hyde_rejects_invalid_top_k():
    with pytest.raises(ValueError, match="top_k must be greater than zero"):
        hyde_retrieve(
            db=None,
            question="What is the leave policy?",
            owner_id=1,
            top_k=0,
        )
