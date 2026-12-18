
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.rag import RAGRequest, RAGResponse
from app.services.rag import answer_question



router = APIRouter(
    prefix="/api/rag",
    tags=["RAG"]
)


@router.post(
    "/ask",
    response_model=RAGResponse,
    status_code=status.HTTP_200_OK
)
def ask_question(
    request: RAGRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        result = answer_question(
            db=db,
            question=request.question,
            owner_id=current_user.id,
            top_k=request.top_k
        )

        return RAGResponse(**result)

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI service could not generate an answer."
        )
