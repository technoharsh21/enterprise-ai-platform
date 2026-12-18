
from unittest.mock import patch

import pytest

from app.services.query_rewriter import rewrite_query


@patch("app.services.query_rewriter.generate_text")
def test_rewrite_query_returns_cleaned_query(mock_generate_text):
    mock_generate_text.return_value = '"employee leave policy eligibility"'

    result = rewrite_query("Who can take employee leave?")

    assert result == "employee leave policy eligibility"
    mock_generate_text.assert_called_once()


@patch("app.services.query_rewriter.generate_text")
def test_rewrite_query_rejects_empty_question(mock_generate_text):
    with pytest.raises(ValueError, match="Question cannot be empty"):
        rewrite_query("   ")

    mock_generate_text.assert_not_called()


@patch("app.services.query_rewriter.generate_text")
def test_rewrite_query_falls_back_on_empty_llm_response(mock_generate_text):
    mock_generate_text.return_value = "   "
    question = "Who is eligible for leave?"

    result = rewrite_query(question)

    assert result == question


@patch("app.services.query_rewriter.generate_text")
def test_rewrite_query_falls_back_when_llm_fails(mock_generate_text):
    mock_generate_text.side_effect = RuntimeError("Gemini API failed")
    question = "Who is eligible for leave?"

    result = rewrite_query(question)

    assert result == question
