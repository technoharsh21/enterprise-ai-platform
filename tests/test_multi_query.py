
from unittest.mock import patch

import pytest

from app.services.multi_query import generate_queries


@patch("app.services.multi_query.generate_text")
def test_generate_queries_returns_unique_queries(mock_generate_text):
    mock_generate_text.return_value = """
    Employee personal device security policy
    BYOD requirements for accessing company resources
    Employee personal device security policy
    """

    result = generate_queries(
        "What security rules apply to personal laptops?"
    )

    assert result == [
        "Employee personal device security policy",
        "BYOD requirements for accessing company resources",
    ]

    mock_generate_text.assert_called_once()


@patch("app.services.multi_query.generate_text")
def test_generate_queries_rejects_empty_question(mock_generate_text):
    with pytest.raises(ValueError, match="Question cannot be empty"):
        generate_queries("   ")

    mock_generate_text.assert_not_called()


@patch("app.services.multi_query.generate_text")
def test_generate_queries_rejects_invalid_query_count(mock_generate_text):
    with pytest.raises(ValueError, match="query_count must be greater than zero"):
        generate_queries(
            "What is the leave policy?",
            query_count=0,
        )

    mock_generate_text.assert_not_called()


@patch("app.services.multi_query.generate_text")
def test_generate_queries_falls_back_on_empty_response(mock_generate_text):
    mock_generate_text.return_value = "   "

    question = "What is the leave policy?"

    result = generate_queries(question)

    assert result == [question]


@patch("app.services.multi_query.generate_text")
def test_generate_queries_falls_back_when_llm_fails(mock_generate_text):
    mock_generate_text.side_effect = RuntimeError("Gemini API failed")

    question = "What is the leave policy?"

    result = generate_queries(question)

    assert result == [question]


@patch("app.services.multi_query.generate_text")
def test_generate_queries_removes_numbering_and_bullets(mock_generate_text):
    mock_generate_text.return_value = """
    1. Employee leave eligibility
    2. Employee leave entitlement
    - Employee leave application process
    """

    result = generate_queries(
        "Explain employee leave policies."
    )

    assert result == [
        "1. Employee leave eligibility",
        "2. Employee leave entitlement",
        "Employee leave application process",
    ]
