from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.user import User


def create_document(db_session, owner_id):
    document = Document(
        original_filename="test.pdf",
        storage_path=f"/tmp/test-{owner_id}.pdf",
        content_type="application/pdf",
        file_size=1024,
        status="processed",
        owner_id=owner_id,
        extracted_text="Test extracted content"
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    return document


def test_retrieve_chunks_in_correct_order(
    db_session,
    auth_client,
    test_user
):
    document = create_document(db_session, test_user.id)

    db_session.add_all([
        DocumentChunk(
            document_id=document.id,
            chunk_index=2,
            content="Third chunk"
        ),
        DocumentChunk(
            document_id=document.id,
            chunk_index=0,
            content="First chunk"
        ),
        DocumentChunk(
            document_id=document.id,
            chunk_index=1,
            content="Second chunk"
        )
    ])

    db_session.commit()

    response = auth_client.get(
        f"/api/documents/{document.id}/chunks"
    )

    assert response.status_code == 200

    chunks = response.json()

    assert len(chunks) == 3
    assert [chunk["chunk_index"] for chunk in chunks] == [0, 1, 2]
    assert [chunk["content"] for chunk in chunks] == [
        "First chunk",
        "Second chunk",
        "Third chunk"
    ]


def test_retrieve_chunks_returns_empty_list(
    db_session,
    auth_client,
    test_user
):
    document = create_document(db_session, test_user.id)

    response = auth_client.get(
        f"/api/documents/{document.id}/chunks"
    )

    assert response.status_code == 200
    assert response.json() == []


def test_cannot_retrieve_another_users_chunks(
    db_session,
    auth_client
):
    another_user = User(
        email="another-user@example.com",
        hashed_password="test-hash",
        is_active=True
    )

    db_session.add(another_user)
    db_session.commit()
    db_session.refresh(another_user)

    document = create_document(
        db_session,
        another_user.id
    )

    db_session.add(
        DocumentChunk(
            document_id=document.id,
            chunk_index=0,
            content="Private document content"
        )
    )

    db_session.commit()

    response = auth_client.get(
        f"/api/documents/{document.id}/chunks"
    )

    assert response.status_code == 404