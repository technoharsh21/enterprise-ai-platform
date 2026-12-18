
import logging

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import SessionLocal, get_db
from app.models.user import User
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.schemas.document import (
    DocumentResponse,
    DocumentExtractionResponse,
    DocumentChunkResponse,
    DocumentChunkingResponse,
)
from app.services.document import (
    upload_document,
    get_all_documents,
    get_document_by_id,
    delete_document,
)
from app.services.document_extraction import (
    extract_document_content,
    DocumentExtractionError,
)
from app.services.document_chunking import chunk_document
from app.services.document_embedding import embed_document


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"],
)


def process_document_background(document_id: int) -> None:
    """
    Process an uploaded document outside the upload request.

    Pipeline:
        Extract -> Chunk -> Embed -> Complete
    """

    db = SessionLocal()

    try:
        document = db.get(Document, document_id)

        if document is None:
            logger.error(
                "Document %s was not found for background processing",
                document_id,
            )
            return

        logger.info("Starting processing for document %s", document_id)

        document.status = "processing"
        db.commit()

        # Stage 1: Extract document content using Docling.
        logger.info("Extracting document %s", document_id)

        extracted_text = extract_document_content(document)

        if not extracted_text.strip():
            raise DocumentExtractionError(
                "No readable content was extracted."
            )

        document.extracted_text = extracted_text
        document.status = "processed"
        db.commit()

        logger.info(
            "Extraction completed for document %s (%s characters)",
            document_id,
            len(extracted_text),
        )

        # Stage 2: Generate and persist chunks.
        logger.info("Chunking document %s", document_id)

        chunks = chunk_document(
            db=db,
            document=document,
        )

        logger.info(
            "Created %s chunks for document %s",
            len(chunks),
            document_id,
        )

        # Stage 3: Generate and persist embeddings.
        logger.info("Generating embeddings for document %s", document_id)

        embedding_result = embed_document(
            db=db,
            document=document,
        )

        logger.info(
            "Generated %s embeddings for document %s",
            embedding_result["embedded_chunks"],
            document_id,
        )

        # Stage 4: Mark the complete pipeline as successful.
        document = db.get(Document, document_id)

        if document is not None:
            document.status = "completed"
            db.commit()

        logger.info(
            "Document %s completed successfully",
            document_id,
        )

    except Exception:
        db.rollback()

        logger.exception(
            "Background processing failed for document %s",
            document_id,
        )

        document = db.get(Document, document_id)

        if document is not None:
            document.status = "failed"
            db.commit()

    finally:
        db.close()


@router.post(
    "/",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        document = upload_document(
            db=db,
            file=file,
            owner_id=current_user.id,
        )

        # Set the status before scheduling the background task.
        document.status = "processing"
        db.commit()
        db.refresh(document)

        background_tasks.add_task(
            process_document_background,
            document.id,
        )

        logger.info(
            "Document %s uploaded and scheduled for processing",
            document.id,
        )

        return document

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )


@router.get(
    "/",
    response_model=list[DocumentResponse],
)
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_all_documents(
        db=db,
        owner_id=current_user.id,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=current_user.id,
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return document


@router.post(
    "/{document_id}/extract",
    response_model=DocumentExtractionResponse,
)
def extract_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=current_user.id,
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    document.status = "processing"
    document.extracted_text = None
    db.commit()

    try:
        extracted_text = extract_document_content(document)

        document.extracted_text = extracted_text
        document.status = "processed"

        db.commit()
        db.refresh(document)

        return document

    except DocumentExtractionError as error:
        db.rollback()

        document = get_document_by_id(
            db=db,
            document_id=document_id,
            owner_id=current_user.id,
        )

        if document is not None:
            document.status = "failed"
            db.commit()

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        )


@router.post(
    "/{document_id}/chunk",
    response_model=DocumentChunkingResponse,
)
def chunk_document_endpoint(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=current_user.id,
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Existing chunking service expects status="processed".
    # Temporarily adapt completed documents for manual re-chunking.
    was_completed = document.status == "completed"

    if was_completed:
        document.status = "processed"
        db.commit()

    try:
        chunks = chunk_document(
            db=db,
            document=document,
        )

        if was_completed:
            document.status = "completed"
            db.commit()

        return DocumentChunkingResponse(
            document_id=document.id,
            total_chunks=len(chunks),
            chunks=chunks,
        )

    except ValueError as error:
        db.rollback()

        if was_completed:
            document = db.get(Document, document_id)
            if document is not None:
                document.status = "completed"
                db.commit()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )


@router.post("/{document_id}/embed")
def embed_document_endpoint(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=current_user.id,
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    was_completed = document.status == "completed"

    if was_completed:
        document.status = "processed"
        db.commit()

    try:
        result = embed_document(
            db=db,
            document=document,
        )

        if was_completed:
            document.status = "completed"
            db.commit()

        return result

    except ValueError as error:
        db.rollback()

        if was_completed:
            document = db.get(Document, document_id)
            if document is not None:
                document.status = "completed"
                db.commit()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )


@router.get(
    "/{document_id}/chunks",
    response_model=list[DocumentChunkResponse],
)
def get_document_chunks(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=current_user.id,
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    statement = (
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index.asc())
    )

    return db.scalars(statement).all()


@router.get(
    "/{document_id}/content",
    response_model=DocumentExtractionResponse,
)
def get_document_content(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=current_user.id,
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    if not document.extracted_text:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document content is not available yet",
        )

    return document


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        deleted = delete_document(
            db=db,
            document_id=document_id,
            owner_id=current_user.id,
        )

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )

        return Response(status_code=status.HTTP_204_NO_CONTENT)

    except OSError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Document record deleted, but file cleanup failed",
        )
