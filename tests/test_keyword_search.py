
from unittest.mock import MagicMock

import pytest

from app.services.keyword_search import keyword_search


def test_keyword_search_rejects_empty_query():
    db = MagicMock()

    with pytest.raises(ValueError, match="Search query cannot be empty"):
        keyword_search(db, "", owner_id=1)


def test_keyword_search_rejects_invalid_top_k():
    db = MagicMock()

    with pytest.raises(ValueError, match="top_k must be greater than zero"):
        keyword_search(db, "phishing", owner_id=1, top_k=0)


def test_keyword_search_returns_ranked_results():
    db = MagicMock()

    chunk = MagicMock()
    chunk.id = 72
    chunk.document_id = 3
    chunk.chunk_index = 42
    chunk.content = "Report phishing incidents immediately."

    db.execute.return_value.all.return_value = [
        (chunk, "employee-handbook-template.pdf", 0.85)
    ]

    results = keyword_search(
        db,
        "phishing incidents",
        owner_id=2,
        top_k=5
    )

    assert len(results) == 1
    assert results[0]["chunk_index"] == 42
    assert results[0]["keyword_score"] == 0.85
    assert results[0]["document_name"] == "employee-handbook-template.pdf"
