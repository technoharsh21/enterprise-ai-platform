
from unittest.mock import patch

import pytest

from app.services.hyde import generate_hypothetical_document


def test_generates_hypothetical_document():
    question = "How should employees report security incidents?"

    hypothetical_document = (
        "Employees must immediately report security incidents "
        "to the designated security team."
    )

    with patch(
        "app.services.hyde.generate_text",
        return_value=hypothetical_document,
    ) as mock_generate:

        result = generate_hypothetical_document(question)

    assert result == hypothetical_document
    mock_generate.assert_called_once()


def test_rejects_empty_question():
    with pytest.raises(ValueError, match="Question cannot be empty"):
        generate_hypothetical_document("")


def test_rejects_whitespace_question():
    with pytest.raises(ValueError, match="Question cannot be empty"):
        generate_hypothetical_document("   ")


def test_falls_back_when_response_is_empty():
    question = "How should employees report security incidents?"

    with patch(
        "app.services.hyde.generate_text",
        return_value="   ",
    ):
        result = generate_hypothetical_document(question)

    assert result == question


def test_falls_back_when_generation_fails():
    question = "How should employees report security incidents?"

    with patch(
        "app.services.hyde.generate_text",
        side_effect=Exception("Gemini API unavailable"),
    ):
        result = generate_hypothetical_document(question)

    assert result == question


def test_strips_generated_document():
    question = "What is the company leave policy?"
    response = "  Employees receive paid leave.  "

    with patch(
        "app.services.hyde.generate_text",
        return_value=response,
    ):
        result = generate_hypothetical_document(question)

    assert result == "Employees receive paid leave."
