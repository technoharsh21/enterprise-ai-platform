
import pytest

from app.services import contextual_compression as compression


def test_split_into_sentences():
    text = (
        "Employees must report phishing. "
        "They must protect company data!\n"
        "Security training is mandatory."
    )

    result = compression.split_into_sentences(text)

    assert result == [
        "Employees must report phishing.",
        "They must protect company data!",
        "Security training is mandatory.",
    ]


def test_split_into_sentences_empty_text():
    assert compression.split_into_sentences("") == []
    assert compression.split_into_sentences("   ") == []


def test_cosine_similarity():
    result = compression.cosine_similarity(
        [1.0, 0.0],
        [0.8, 0.6],
    )

    assert result == pytest.approx(0.8)


def test_cosine_similarity_dimension_mismatch():
    with pytest.raises(ValueError):
        compression.cosine_similarity(
            [1.0, 0.0],
            [1.0],
        )


def test_compress_documents_selects_relevant_sentences(monkeypatch):
    monkeypatch.setattr(
        compression,
        "generate_query_embedding",
        lambda question: [1.0, 0.0],
    )

    def fake_generate_embeddings(texts):
        return [
            [0.9, 0.43589],  # Relevant
            [0.1, 0.99499],  # Not relevant
            [0.8, 0.6],      # Relevant
        ]

    monkeypatch.setattr(
        compression,
        "generate_embeddings",
        fake_generate_embeddings,
    )

    documents = [
        {
            "document_id": 1,
            "document_name": "employee-handbook.pdf",
            "chunk_id": 10,
            "chunk_index": 2,
            "content": (
                "Employees must report phishing immediately. "
                "Employees receive annual training. "
                "Suspicious emails must be reported."
            ),
        }
    ]

    result = compression.compress_documents(
        question="How should employees report phishing?",
        documents=documents,
        similarity_threshold=0.5,
        max_sentences_per_chunk=5,
        context_window=0,
    )

    assert len(result) == 1

    assert result[0]["content"] == (
        "Employees must report phishing immediately. "
        "Suspicious emails must be reported."
    )


def test_compression_preserves_original_metadata(monkeypatch):
    monkeypatch.setattr(
        compression,
        "generate_query_embedding",
        lambda question: [1.0, 0.0],
    )

    monkeypatch.setattr(
        compression,
        "generate_embeddings",
        lambda texts: [[1.0, 0.0]],
    )

    document = {
        "document_id": 5,
        "document_name": "policy.pdf",
        "chunk_id": 20,
        "chunk_index": 4,
        "similarity": 0.91,
        "content": "Employees must report security incidents.",
    }

    result = compression.compress_documents(
        question="How should employees report incidents?",
        documents=[document],
        similarity_threshold=0.5,
    )

    assert result[0]["document_id"] == 5
    assert result[0]["document_name"] == "policy.pdf"
    assert result[0]["chunk_id"] == 20
    assert result[0]["chunk_index"] == 4
    assert result[0]["similarity"] == 0.91


def test_compression_respects_max_sentences(monkeypatch):
    monkeypatch.setattr(
        compression,
        "generate_query_embedding",
        lambda question: [1.0, 0.0],
    )

    monkeypatch.setattr(
        compression,
        "generate_embeddings",
        lambda texts: [
            [0.8, 0.6],
            [0.9, 0.43589],
            [0.7, 0.71414],
        ],
    )

    document = {
        "content": (
            "First relevant sentence. "
            "Second relevant sentence. "
            "Third relevant sentence."
        )
    }

    result = compression.compress_documents(
        question="Tell me about this topic.",
        documents=[document],
        similarity_threshold=0.5,
        max_sentences_per_chunk=2,
        context_window=0,
    )

    assert result[0]["content"] == (
        "First relevant sentence. "
        "Second relevant sentence."
    )


def test_compression_preserves_irrelevant_chunks_as_fallback(monkeypatch):
    monkeypatch.setattr(
        compression,
        "generate_query_embedding",
        lambda question: [1.0, 0.0],
    )

    monkeypatch.setattr(
        compression,
        "generate_embeddings",
        lambda texts: [[0.1, 0.99499]],
    )

    result = compression.compress_documents(
        question="How should employees report phishing?",
        documents=[{"content": "Employees receive annual training."}],
        similarity_threshold=0.5,
    )

    assert len(result) == 1
    assert result[0]["content"] == (
        "Employees receive annual training."
        )


def test_compression_returns_empty_for_no_documents():
    result = compression.compress_documents(
        question="How should employees report phishing?",
        documents=[],
    )

    assert result == []


@pytest.mark.parametrize(
    "question,documents,threshold,max_sentences",
    [
        ("", [{"content": "Some text."}], 0.5, 5),
        ("Question?", [{"content": "Some text."}], -0.1, 5),
        ("Question?", [{"content": "Some text."}], 1.1, 5),
        ("Question?", [{"content": "Some text."}], 0.5, 0),
    ],
)
def test_compression_validates_inputs(
    question,
    documents,
    threshold,
    max_sentences,
):
    with pytest.raises(ValueError):
        compression.compress_documents(
            question=question,
            documents=documents,
            similarity_threshold=threshold,
            max_sentences_per_chunk=max_sentences,
        )


def test_compression_rejects_embedding_count_mismatch(monkeypatch):
    monkeypatch.setattr(
        compression,
        "generate_query_embedding",
        lambda question: [1.0, 0.0],
    )

    monkeypatch.setattr(
        compression,
        "generate_embeddings",
        lambda texts: [[1.0, 0.0]],
    )

    document = {
        "content": (
            "First sentence. "
            "Second sentence. "
            "Third sentence."
        )
    }

    with pytest.raises(ValueError, match="embedding"):
        compression.compress_documents(
            question="What is this about?",
            documents=[document],
        )


def test_compression_preserves_adjacent_sentences(monkeypatch):
    monkeypatch.setattr(
        compression,
        "generate_query_embedding",
        lambda question: [1.0, 0.0],
    )

    monkeypatch.setattr(
        compression,
        "generate_embeddings",
        lambda texts: [
            [0.1, 0.99499],  # Sentence 1: Not relevant
            [1.0, 0.0],      # Sentence 2: Relevant
            [0.1, 0.99499],  # Sentence 3: Not relevant
        ],
    )

    document = {
        "content": (
            "Employees are eligible for family leave. "
            "Eligible employees may receive up to 12 weeks of leave. "
            "However, employees must satisfy eligibility requirements."
        )
    }

    result = compression.compress_documents(
        question="How many weeks of family leave are available?",
        documents=[document],
        similarity_threshold=0.5,
        max_sentences_per_chunk=5,
        context_window=1,
    )

    assert len(result) == 1

    assert result[0]["content"] == (
        "Employees are eligible for family leave. "
        "Eligible employees may receive up to 12 weeks of leave. "
        "However, employees must satisfy eligibility requirements."
    )


def test_compression_preserves_dates_numbers_and_exceptions(monkeypatch):
    monkeypatch.setattr(
        compression,
        "generate_query_embedding",
        lambda question: [1.0, 0.0],
    )

    monkeypatch.setattr(
        compression,
        "generate_embeddings",
        lambda texts: [
            [0.1, 0.99499],  # Date: Not independently relevant
            [1.0, 0.0],      # Main fact: Relevant
            [0.1, 0.99499],  # Exception: Not independently relevant
        ],
    )

    document = {
        "content": (
            "This policy became effective January 1, 2026. "
            "Eligible employees may take up to 12 weeks of family leave. "
            "This entitlement does not apply during disciplinary suspension."
        )
    }

    result = compression.compress_documents(
        question="How many weeks of family leave can eligible employees take?",
        documents=[document],
        similarity_threshold=0.5,
        max_sentences_per_chunk=5,
        context_window=1,
    )

    assert len(result) == 1

    assert result[0]["content"] == (
        "This policy became effective January 1, 2026. "
        "Eligible employees may take up to 12 weeks of family leave. "
        "This entitlement does not apply during disciplinary suspension."
    )


def test_compression_preserves_original_chunk_when_no_sentences_are_relevant(
    monkeypatch,
):
    monkeypatch.setattr(
        compression,
        "generate_query_embedding",
        lambda question: [1.0, 0.0],
    )

    monkeypatch.setattr(
        compression,
        "generate_embeddings",
        lambda texts: [[0.1, 0.99499]],
    )

    document = {
        "document_id": 10,
        "document_name": "employee-policy.pdf",
        "chunk_id": 50,
        "chunk_index": 3,
        "content": "Employees must follow special policy exceptions.",
    }

    result = compression.compress_documents(
        question="What is the travel reimbursement policy?",
        documents=[document],
        similarity_threshold=0.5,
    )

    assert len(result) == 1
    assert result[0] == document
    assert result[0]["content"] == document["content"]
    assert result[0] is not document
