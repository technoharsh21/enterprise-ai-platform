
from unittest.mock import MagicMock, patch

import pytest

from app.models.document_chunk import EMBEDDING_DIMENSIONS
from app.services.semantic_search import semantic_search


def create_mock_db():
    db = MagicMock()
    db.execute.return_value.all.return_value = []
    return db


def test_generates_embedding_when_not_provided():
    db = create_mock_db()
    query = "What is the leave policy?"

    with patch(
        "app.services.semantic_search.generate_query_embedding",
        return_value=[0.1] * EMBEDDING_DIMENSIONS,
    ) as mock_embedding:
        result = semantic_search(
            db=db,
            query=query,
            owner_id=1,
        )

    assert result == []
    mock_embedding.assert_called_once_with(query)
    db.execute.assert_called_once()


def test_uses_provided_embedding():
    db = create_mock_db()
    query = "What is the leave policy?"
    embedding = [0.1] * EMBEDDING_DIMENSIONS

    with patch(
        "app.services.semantic_search.generate_query_embedding"
    ) as mock_embedding:
        result = semantic_search(
            db=db,
            query=query,
            owner_id=1,
            query_embedding=embedding,
        )

    assert result == []
    mock_embedding.assert_not_called()
    db.execute.assert_called_once()


def test_rejects_invalid_embedding_dimensions():
    db = create_mock_db()

    with pytest.raises(ValueError, match="Expected"):
        semantic_search(
            db=db,
            query="What is the leave policy?",
            owner_id=1,
            query_embedding=[0.1, 0.2],
        )


def test_rejects_empty_query():
    db = create_mock_db()

    with pytest.raises(ValueError, match="Search query cannot be empty"):
        semantic_search(
            db=db,
            query=" ",
            owner_id=1,
            query_embedding=[0.1] * EMBEDDING_DIMENSIONS,
        )


def test_rejects_invalid_top_k():
    db = create_mock_db()

    with pytest.raises(ValueError, match="top_k must be greater than zero"):
        semantic_search(
            db=db,
            query="What is the leave policy?",
            owner_id=1,
            top_k=0,
        )
