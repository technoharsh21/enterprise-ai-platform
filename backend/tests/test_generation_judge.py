
import pytest

from app.services.generation_judge import (
    _extract_json,
    evaluate_generation_batch,
)


def test_extract_json_valid_response():
    response = '{"results": []}'

    assert _extract_json(response) == {"results": []}


def test_extract_json_with_markdown_fence():
    response = """```json
{"results": []}
```"""

    assert _extract_json(response) == {"results": []}


def test_extract_json_with_surrounding_text():
    response = 'Here is the result: {"results": []}'

    assert _extract_json(response) == {"results": []}


def test_extract_json_invalid_response():
    with pytest.raises(ValueError):
        _extract_json("This is not JSON")


def test_empty_batch_does_not_call_gemini(monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("Gemini should not be called")

    monkeypatch.setattr(
        "app.services.generation_judge.generate_text",
        fail_if_called,
    )

    assert evaluate_generation_batch([]) == []


def test_missing_required_field():
    cases = [
        {
            "id": "case_1",
            "expected_facts": [],
            "answer": "Generated answer",
            # context is missing
        }
    ]

    with pytest.raises(ValueError, match="missing fields"):
        evaluate_generation_batch(cases)


def test_valid_generation_evaluation(monkeypatch):
    judge_response = """
    {
        "results": [
            {
                "id": "case_1",
                "fact_results": [
                    {
                        "fact_index": 0,
                        "conveyed": true,
                        "supported": true,
                        "explanation": "The answer correctly paraphrases the fact."
                    }
                ],
                "unsupported_claims": []
            }
        ]
    }
    """

    def mock_generate_text(*args, **kwargs):
        return judge_response

    monkeypatch.setattr(
        "app.services.generation_judge.generate_text",
        mock_generate_text,
    )

    cases = [
        {
            "id": "case_1",
            "expected_facts": ["Employees receive 12 weeks of leave."],
            "answer": "Eligible employees can take twelve weeks of leave.",
            "context": [
                {
                    "document_name": "handbook.pdf",
                    "chunk_index": 1,
                    "content": "Eligible employees may take up to 12 weeks of leave.",
                }
            ],
        }
    ]

    results = evaluate_generation_batch(cases)

    assert len(results) == 1
    assert results[0]["id"] == "case_1"
    assert results[0]["fact_results"][0]["conveyed"] is True
    assert results[0]["fact_results"][0]["supported"] is True


def test_rejects_missing_test_case_result(monkeypatch):
    monkeypatch.setattr(
        "app.services.generation_judge.generate_text",
        lambda *args, **kwargs: '{"results": []}',
    )

    cases = [
        {
            "id": "case_1",
            "expected_facts": [],
            "answer": "Answer",
            "context": [],
        }
    ]

    with pytest.raises(ValueError, match="missing, duplicate"):
        evaluate_generation_batch(cases)


def test_rejects_duplicate_fact_indexes(monkeypatch):
    judge_response = """
    {
        "results": [
            {
                "id": "case_1",
                "fact_results": [
                    {
                        "fact_index": 0,
                        "conveyed": true,
                        "supported": true,
                        "explanation": "First result."
                    },
                    {
                        "fact_index": 0,
                        "conveyed": true,
                        "supported": true,
                        "explanation": "Duplicate result."
                    }
                ],
                "unsupported_claims": []
            }
        ]
    }
    """

    monkeypatch.setattr(
        "app.services.generation_judge.generate_text",
        lambda *args, **kwargs: judge_response,
    )

    cases = [
        {
            "id": "case_1",
            "expected_facts": ["Fact one", "Fact two"],
            "answer": "Answer",
            "context": [],
        }
    ]

    with pytest.raises(ValueError, match="Invalid fact index"):
        evaluate_generation_batch(cases)
