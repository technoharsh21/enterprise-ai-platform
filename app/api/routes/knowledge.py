
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.dependencies import get_current_user
from app.models.user import User

from app.schemas.knowledge import (
    KnowledgeCreate,
    KnowledgeUpdate,
    KnowledgeResponse
)
from app.schemas.common import PaginatedResponse

from app.services.knowledge import (
    create_knowledge,
    get_all_knowledge,
    get_knowledge_by_id,
    update_knowledge,
    delete_knowledge
)


router = APIRouter(
    prefix="/api/knowledge",
    tags=["Knowledge"]
)


@router.post(
    "/",
    response_model=KnowledgeResponse,
    status_code=status.HTTP_201_CREATED
)
def create_knowledge_item(
    knowledge_data: KnowledgeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return create_knowledge(
        db=db,
        knowledge_data=knowledge_data,
        owner_id=current_user.id
    )


@router.get(
    "/",
    response_model=PaginatedResponse[KnowledgeResponse]
)
def list_knowledge(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_all_knowledge(
        db=db,
        owner_id=current_user.id,
        skip=skip,
        limit=limit
    )


@router.get(
    "/{knowledge_id}",
    response_model=KnowledgeResponse
)
def get_knowledge(
    knowledge_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    knowledge = get_knowledge_by_id(
        db=db,
        knowledge_id=knowledge_id,
        owner_id=current_user.id
    )

    if knowledge is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge item not found"
        )

    return knowledge


@router.put(
    "/{knowledge_id}",
    response_model=KnowledgeResponse
)
def update_knowledge_item(
    knowledge_id: int,
    knowledge_data: KnowledgeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    knowledge = update_knowledge(
        db=db,
        knowledge_id=knowledge_id,
        owner_id=current_user.id,
        knowledge_data=knowledge_data
    )

    if knowledge is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge item not found"
        )

    return knowledge


@router.delete(
    "/{knowledge_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_knowledge_item(
    knowledge_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    deleted = delete_knowledge(
        db=db,
        knowledge_id=knowledge_id,
        owner_id=current_user.id
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge item not found"
        )

    return None
