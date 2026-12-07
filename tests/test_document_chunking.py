
from sqlalchemy import select, func

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.user import User
from app.core.security import hash_password
import pytest
import tiktoken

from app.services.document_chunking import chunk_markdown_by_section


def create_processed_document(db_session, owner_id):
    """
    Create a processed document with enough text
    to generate multiple chunks.
    """

    sentence = (
        "The knowledge platform stores useful information "
        "for retrieval."
    )

    paragraphs = [
        " ".join([sentence] * 100)
        for _ in range(3)
    ]

    document = Document(
        original_filename="chunking-test.pdf",
        storage_path="/tmp/chunking-test.pdf",
        content_type="application/pdf",
        file_size=1024,
        status="processed",
        extracted_text="\n\n".join(paragraphs),
        owner_id=owner_id
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    return document


def test_chunk_document_api(
    auth_client,
    test_user,
    db_session
):
    document = create_processed_document(
        db_session,
        test_user.id
    )

    response = auth_client.post(
        f"/api/documents/{document.id}/chunk"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["document_id"] == document.id
    assert data["total_chunks"] > 1
    assert len(data["chunks"]) == data["total_chunks"]

    # Verify sequential chunk indexes.
    indexes = [
        chunk["chunk_index"]
        for chunk in data["chunks"]
    ]

    assert indexes == list(range(data["total_chunks"]))

    # Verify every chunk contains content.
    for chunk in data["chunks"]:
        assert chunk["content"].strip()
        assert chunk["document_id"] == document.id


def test_chunks_are_persisted_in_database(
    auth_client,
    test_user,
    db_session
):
    document = create_processed_document(
        db_session,
        test_user.id
    )

    response = auth_client.post(
        f"/api/documents/{document.id}/chunk"
    )

    assert response.status_code == 200

    saved_chunks = db_session.scalars(
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document.id)
        .order_by(DocumentChunk.chunk_index)
    ).all()

    assert len(saved_chunks) == response.json()["total_chunks"]

    for index, chunk in enumerate(saved_chunks):
        assert chunk.chunk_index == index
        assert chunk.content.strip()


def test_chunking_is_idempotent(
    auth_client,
    test_user,
    db_session
):
    document = create_processed_document(
        db_session,
        test_user.id
    )

    first_response = auth_client.post(
        f"/api/documents/{document.id}/chunk"
    )

    assert first_response.status_code == 200

    first_contents = [
        chunk["content"]
        for chunk in first_response.json()["chunks"]
    ]

    first_count = db_session.scalar(
        select(func.count())
        .select_from(DocumentChunk)
        .where(DocumentChunk.document_id == document.id)
    )

    # Run chunking again for the same document.
    second_response = auth_client.post(
        f"/api/documents/{document.id}/chunk"
    )

    assert second_response.status_code == 200

    second_contents = [
        chunk["content"]
        for chunk in second_response.json()["chunks"]
    ]

    second_count = db_session.scalar(
        select(func.count())
        .select_from(DocumentChunk)
        .where(DocumentChunk.document_id == document.id)
    )

    # Reprocessing must not create duplicate chunks.
    assert first_count == second_count
    assert first_contents == second_contents


def test_cannot_chunk_another_users_document(
    auth_client,
    db_session
):
    another_user = User(
        email="chunk-owner@example.com",
        hashed_password=hash_password("Owner@12345"),
        is_active=True
    )

    db_session.add(another_user)
    db_session.commit()
    db_session.refresh(another_user)

    document = create_processed_document(
        db_session,
        another_user.id
    )

    response = auth_client.post(
        f"/api/documents/{document.id}/chunk"
    )

    assert response.status_code == 404

    # Verify that no chunks were created.
    saved_chunks = db_session.scalars(
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document.id)
    ).all()

    assert len(saved_chunks) == 0


def test_cannot_chunk_unprocessed_document(
    auth_client,
    test_user,
    db_session
):
    document = Document(
        original_filename="unprocessed.pdf",
        storage_path="/tmp/unprocessed.pdf",
        content_type="application/pdf",
        file_size=1024,
        status="uploaded",
        owner_id=test_user.id
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    response = auth_client.post(
        f"/api/documents/{document.id}/chunk"
    )

    assert response.status_code == 409
    assert "processed" in response.json()["detail"].lower()


def test_policies_are_kept_separate():
    text = """
## Part 1. Leave

## Family and medical leave policy (FMLA)

## Who is eligible

Employees must meet the FMLA eligibility requirements.

## Military leave policy

## Who this covers

This policy covers employees serving in the military.
"""

    chunks = chunk_markdown_by_section(text)

    fmla_chunks = [
        chunk for chunk in chunks
        if "Family and medical leave policy" in chunk
    ]

    military_chunks = [
        chunk for chunk in chunks
        if "Military leave policy" in chunk
    ]

    assert len(fmla_chunks) == 1
    assert len(military_chunks) == 1

    assert "FMLA eligibility requirements" in fmla_chunks[0]
    assert "serving in the military" not in fmla_chunks[0]

    assert "serving in the military" in military_chunks[0]
    assert "FMLA eligibility requirements" not in military_chunks[0]


def test_parent_headings_and_subheadings_are_preserved():
    text = """
## Part 1. Leave

## Family and medical leave policy (FMLA)

## Purpose

This policy explains family and medical leave.

## Who is eligible

Employees must meet the eligibility requirements.
"""

    chunks = chunk_markdown_by_section(text)

    assert len(chunks) == 1

    chunk = chunks[0]

    assert "## Part 1. Leave" in chunk
    assert "## Family and medical leave policy (FMLA)" in chunk
    assert "## Purpose" in chunk
    assert "## Who is eligible" in chunk


def test_acknowledgement_is_a_separate_section():
    text = """
## Part 8. Workplace

## Gifts and hospitality policy

## What is allowed

Employees may accept modest gifts.

## Acknowledgement of receipt

I have received the employee handbook.
"""

    chunks = chunk_markdown_by_section(text)

    acknowledgement_chunks = [
        chunk for chunk in chunks
        if "## Acknowledgement of receipt" in chunk
    ]

    gifts_chunks = [
        chunk for chunk in chunks
        if "## Gifts and hospitality policy" in chunk
    ]

    assert len(acknowledgement_chunks) == 1
    assert len(gifts_chunks) == 1

    assert "I have received the employee handbook" in acknowledgement_chunks[0]
    assert "I have received the employee handbook" not in gifts_chunks[0]


def test_oversized_policy_is_split_within_token_limit():
    text = """
## Part 1. Leave

## Family and medical leave policy

""" + "\n\n".join(
        f"Employees should follow the leave procedure carefully. "
        f"Policy detail number {index}."
        for index in range(100)
    )

    chunk_size = 300

    chunks = chunk_markdown_by_section(
        text,
        chunk_size=chunk_size,
        chunk_overlap=40
    )

    encoding = tiktoken.get_encoding("cl100k_base")

    assert len(chunks) > 1

    for chunk in chunks:
        assert len(encoding.encode(chunk)) <= chunk_size
        assert "## Family and medical leave policy" in chunk
        assert "## Part 1. Leave" in chunk


def test_plain_text_documents_are_supported():
    text = (
        "The knowledge platform stores useful information "
        "for retrieval. "
    ) * 500

    chunks = chunk_markdown_by_section(
        text,
        chunk_size=300,
        chunk_overlap=40
    )

    assert len(chunks) > 1

    for chunk in chunks:
        assert chunk.strip()
        assert "Document content" in chunk


@pytest.mark.parametrize(
    "chunk_size, chunk_overlap",
    [
        (0, 0),
        (-1, 0),
        (100, -1),
        (100, 100),
        (100, 150),
    ]
)
def test_invalid_chunk_configuration_raises_error(
    chunk_size,
    chunk_overlap
):
    with pytest.raises(ValueError):
        chunk_markdown_by_section(
            "Some document content.",
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
