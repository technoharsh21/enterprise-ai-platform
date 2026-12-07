
from unittest.mock import patch

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.rag import answer_question


def create_document_with_chunk(db_session, owner_id, content):
    document = Document(
        original_filename="employee_handbook.pdf",
        storage_path="/tmp/employee_handbook.pdf",
        content_type="application/pdf",
        file_size=1024,
        status="processed",
        owner_id=owner_id,
        extracted_text=content,
    )

    db_session.add(document)
    db_session.flush()

    # Generate a real embedding using the configured embedding model.
    from app.services.embedding import generate_embedding

    chunk = DocumentChunk(
        document_id=document.id,
        chunk_index=0,
        content=content,
        embedding=generate_embedding(content),
    )

    db_session.add(chunk)
    db_session.commit()
    db_session.refresh(chunk)

    return document, chunk


def test_rag_generates_answer_with_sources(db_session, test_user):
    content = (
        "Employees are entitled to 20 days of paid annual leave "
        "every calendar year."
    )

    document, chunk = create_document_with_chunk(
        db_session,
        test_user.id,
        content,
    )

    with patch(
        "app.services.rag.generate_text",
        return_value="Employees receive 20 days of paid annual leave.",
    ) as mock_generate:
        result = answer_question(
            db=db_session,
            question="How many annual leave days do employees receive?",
            owner_id=test_user.id,
        )

    assert result["answer"] == (
        "Employees receive 20 days of paid annual leave."
    )
    assert result["question"] == (
        "How many annual leave days do employees receive?"
    )

    assert len(result["sources"]) > 0
    assert result["sources"][0]["document_id"] == document.id
    assert result["sources"][0]["chunk_id"] == chunk.id

    mock_generate.assert_called_once()


def test_rag_returns_message_when_no_chunks_found(db_session, test_user):
    with patch("app.services.rag.generate_text") as mock_generate:
        result = answer_question(
            db=db_session,
            question="What is the company's leave policy?",
            owner_id=test_user.id,
        )

    assert result["answer"] == (
        "I could not find relevant information "
        "in your uploaded documents."
    )
    assert result["sources"] == []

    mock_generate.assert_not_called()


def test_rag_does_not_access_another_users_documents(
    db_session,
    test_user,
):
    content = (
        "Employees receive 20 days of paid annual leave."
    )

    create_document_with_chunk(
        db_session,
        test_user.id,
        content,
    )

    another_owner_id = test_user.id + 1000

    with patch("app.services.rag.generate_text") as mock_generate:
        result = answer_question(
            db=db_session,
            question="How many annual leave days are available?",
            owner_id=another_owner_id,
        )

    assert result["sources"] == []
    mock_generate.assert_not_called()
