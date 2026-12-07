
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.search import (
    SemanticSearchRequest,
    SemanticSearchResponse,
    HybridSearchResponse
)
from app.services.semantic_search import semantic_search
from app.services.hybrid_search import hybrid_search


router = APIRouter(
    prefix="/api/search",
    tags=["Document Search"]
)


@router.post(
    "/",
    response_model=SemanticSearchResponse,
    status_code=status.HTTP_200_OK
)
def search_documents(
    request: SemanticSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Search documents using semantic search."""

    try:
        results = semantic_search(
            db=db,
            query=request.query,
            owner_id=current_user.id,
            top_k=request.top_k
        )

        return SemanticSearchResponse(
            query=request.query,
            total_results=len(results),
            results=results
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )


@router.post(
    "/hybrid",
    response_model=HybridSearchResponse,
    status_code=status.HTTP_200_OK
)
def search_documents_hybrid(
    request: SemanticSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Search documents using semantic and keyword search."""

    try:
        results = hybrid_search(
            db=db,
            query=request.query,
            owner_id=current_user.id,
            top_k=request.top_k
        )

        return HybridSearchResponse(
            query=request.query,
            total_results=len(results),
            results=results
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )
