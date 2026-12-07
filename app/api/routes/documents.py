
from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Response,
    UploadFile,
    status
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.document_chunk import DocumentChunk
from app.schemas.document import (
    DocumentResponse,
    DocumentExtractionResponse,
    DocumentChunkResponse,
    DocumentChunkingResponse
)
from app.services.document import (
    upload_document,
    get_all_documents,
    get_document_by_id,
    delete_document
)
from app.services.document_extraction import (
    extract_document_content,
    DocumentExtractionError
)
from app.services.document_chunking import chunk_document
from app.services.document_embedding import embed_document


router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"]
)


@router.post(
    "/",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        return upload_document(
            db=db,
            file=file,
            owner_id=current_user.id
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )


@router.get(
    "/",
    response_model=list[DocumentResponse]
)
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_all_documents(
        db=db,
        owner_id=current_user.id
    )


@router.get(
    "/{document_id}",
    response_model=DocumentResponse
)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=current_user.id
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    return document


@router.post(
    "/{document_id}/extract",
    response_model=DocumentExtractionResponse
)
def extract_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=current_user.id
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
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
            owner_id=current_user.id
        )

        if document is not None:
            document.status = "failed"
            db.commit()

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error)
        )


@router.post(
    "/{document_id}/chunk",
    response_model=DocumentChunkingResponse
)
def chunk_document_endpoint(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=current_user.id
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    try:
        chunks = chunk_document(
            db=db,
            document=document
        )

        return DocumentChunkingResponse(
            document_id=document.id,
            total_chunks=len(chunks),
            chunks=chunks
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


@router.post(
    "/{document_id}/embed"
)
def embed_document_endpoint(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=current_user.id
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    try:
        return embed_document(
            db=db,
            document=document
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


@router.get(
    "/{document_id}/chunks",
    response_model=list[DocumentChunkResponse]
)
def get_document_chunks(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=current_user.id
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    statement = (
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index.asc())
    )

    return db.scalars(statement).all()


@router.get(
    "/{document_id}/content",
    response_model=DocumentExtractionResponse
)
def get_document_content(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        owner_id=current_user.id
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    if document.status != "processed" or document.extracted_text is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document extraction has not been completed"
        )

    return document


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def remove_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        deleted = delete_document(
            db=db,
            document_id=document_id,
            owner_id=current_user.id
        )

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )

        return Response(status_code=status.HTTP_204_NO_CONTENT)

    except OSError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Document record deleted, but file cleanup failed"
        )
