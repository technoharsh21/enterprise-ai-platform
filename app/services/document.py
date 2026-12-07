
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import (
    DOCUMENT_STORAGE_DIR,
    MAX_DOCUMENT_SIZE,
    ALLOWED_DOCUMENT_TYPES
)
from app.models.document import Document


def validate_document(file: UploadFile) -> None:
    if not file.filename:
        raise ValueError("Filename is required")

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_DOCUMENT_TYPES.values():
        raise ValueError("Only PDF and DOCX files are allowed")

    if file.content_type not in ALLOWED_DOCUMENT_TYPES:
        raise ValueError("Unsupported document content type")


def upload_document(
    db: Session,
    file: UploadFile,
    owner_id: int
) -> Document:
    validate_document(file)

    DOCUMENT_STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    extension = Path(file.filename).suffix.lower()
    unique_filename = f"{uuid.uuid4().hex}{extension}"
    file_path = DOCUMENT_STORAGE_DIR / unique_filename

    file_size = 0

    try:
        with file_path.open("xb") as destination:
            while chunk := file.file.read(1024 * 1024):
                file_size += len(chunk)

                if file_size > MAX_DOCUMENT_SIZE:
                    raise ValueError(
                        "Document size exceeds the maximum allowed size of 10 MB"
                    )

                destination.write(chunk)

        if file_size == 0:
            raise ValueError("Uploaded document is empty")

        document = Document(
            original_filename=Path(file.filename).name,
            storage_path=str(file_path.resolve()),
            content_type=file.content_type,
            file_size=file_size,
            status="uploaded",
            owner_id=owner_id
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        return document

    except Exception:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise


def get_all_documents(db: Session, owner_id: int):
    statement = (
        select(Document)
        .where(Document.owner_id == owner_id)
        .order_by(Document.id.desc())
    )

    return db.scalars(statement).all()


def get_document_by_id(
    db: Session,
    document_id: int,
    owner_id: int
):
    statement = select(Document).where(
        Document.id == document_id,
        Document.owner_id == owner_id
    )

    return db.scalar(statement)


def delete_document(
    db: Session,
    document_id: int,
    owner_id: int
) -> bool:
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=owner_id
    )

    if document is None:
        return False

    file_path = Path(document.storage_path)

    try:
        db.delete(document)
        db.commit()

    except Exception:
        db.rollback()
        raise

    # Delete the physical file after the database commit.
    if file_path.exists():
        file_path.unlink()

    return True
