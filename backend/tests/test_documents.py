
from pathlib import Path

from app.models.document import Document
from app.models.user import User
from app.core.security import hash_password


def test_upload_document(auth_client, monkeypatch, tmp_path):
    import app.services.document as document_service

    monkeypatch.setattr(
        document_service,
        "DOCUMENT_STORAGE_DIR",
        tmp_path
    )

    response = auth_client.post(
        "/api/documents/",
        files={
            "file": (
                "test.pdf",
                b"%PDF-1.4 test document content",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 201
    assert response.json()["original_filename"] == "test.pdf"
    assert response.json()["content_type"] == "application/pdf"

    uploaded_files = list(tmp_path.iterdir())
    assert len(uploaded_files) == 1


def test_list_documents(auth_client):
    response = auth_client.get("/api/documents/")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_document_details(
    auth_client,
    monkeypatch,
    tmp_path
):
    import app.services.document as document_service

    monkeypatch.setattr(
        document_service,
        "DOCUMENT_STORAGE_DIR",
        tmp_path
    )

    upload_response = auth_client.post(
        "/api/documents/",
        files={
            "file": (
                "details.pdf",
                b"%PDF-1.4 details test",
                "application/pdf"
            )
        }
    )

    document_id = upload_response.json()["id"]

    response = auth_client.get(
        f"/api/documents/{document_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == document_id

    # Internal fields must not be exposed.
    assert "storage_path" not in response.json()
    assert "owner_id" not in response.json()


def test_delete_document(
    auth_client,
    monkeypatch,
    tmp_path
):
    import app.services.document as document_service

    monkeypatch.setattr(
        document_service,
        "DOCUMENT_STORAGE_DIR",
        tmp_path
    )

    upload_response = auth_client.post(
        "/api/documents/",
        files={
            "file": (
                "delete.pdf",
                b"%PDF-1.4 delete test",
                "application/pdf"
            )
        }
    )

    document_id = upload_response.json()["id"]
    uploaded_file = list(tmp_path.iterdir())[0]

    assert uploaded_file.exists()

    response = auth_client.delete(
        f"/api/documents/{document_id}"
    )

    assert response.status_code == 204
    assert not uploaded_file.exists()

    detail_response = auth_client.get(
        f"/api/documents/{document_id}"
    )

    assert detail_response.status_code == 404


def test_get_nonexistent_document(auth_client):
    response = auth_client.get("/api/documents/999999")

    assert response.status_code == 404


def test_delete_nonexistent_document(auth_client):
    response = auth_client.delete("/api/documents/999999")

    assert response.status_code == 404


def test_cannot_access_another_users_document(
    auth_client,
    db_session,
    tmp_path
):
    file_path = tmp_path / "private.pdf"
    file_path.write_bytes(b"%PDF-1.4 private document")

    another_user = User(
        email="another@example.com",
        hashed_password=hash_password("Another@123"),
        is_active=True
    )

    db_session.add(another_user)
    db_session.commit()
    db_session.refresh(another_user)

    document = Document(
        original_filename="private.pdf",
        storage_path=str(file_path.resolve()),
        content_type="application/pdf",
        file_size=file_path.stat().st_size,
        status="uploaded",
        owner_id=another_user.id
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    response = auth_client.get(
        f"/api/documents/{document.id}"
    )

    assert response.status_code == 404


def test_cannot_delete_another_users_document(
    auth_client,
    db_session,
    tmp_path
):
    file_path = tmp_path / "protected.pdf"
    file_path.write_bytes(b"%PDF-1.4 protected document")

    another_user = User(
        email="protected@example.com",
        hashed_password=hash_password("Protected@123"),
        is_active=True
    )

    db_session.add(another_user)
    db_session.commit()
    db_session.refresh(another_user)

    document = Document(
        original_filename="protected.pdf",
        storage_path=str(file_path.resolve()),
        content_type="application/pdf",
        file_size=file_path.stat().st_size,
        status="uploaded",
        owner_id=another_user.id
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    response = auth_client.delete(
        f"/api/documents/{document.id}"
    )

    assert response.status_code == 404

    # Another user's physical file must remain untouched.
    assert file_path.exists()


def test_reject_unsupported_document_type(auth_client):
    response = auth_client.post(
        "/api/documents/",
        files={
            "file": (
                "malware.exe",
                b"test content",
                "application/octet-stream"
            )
        }
    )

    assert response.status_code == 400
