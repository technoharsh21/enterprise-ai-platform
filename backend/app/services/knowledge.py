
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import Knowledge
from app.schemas.knowledge import KnowledgeCreate, KnowledgeUpdate
from app.core.pagination import paginate


def create_knowledge(
    db: Session,
    knowledge_data: KnowledgeCreate,
    owner_id: int
) -> Knowledge:
    new_knowledge = Knowledge(
        title=knowledge_data.title,
        content=knowledge_data.content,
        owner_id=owner_id
    )

    db.add(new_knowledge)
    db.commit()
    db.refresh(new_knowledge)

    return new_knowledge


def get_all_knowledge(
    db: Session,
    owner_id: int,
    skip: int = 0,
    limit: int = 10
):
    return paginate(
        db=db,
        model=Knowledge,
        skip=skip,
        limit=limit,
        where_clause=(Knowledge.owner_id == owner_id)
    )


def get_knowledge_by_id(
    db: Session,
    knowledge_id: int,
    owner_id: int
):
    statement = select(Knowledge).where(
        Knowledge.id == knowledge_id,
        Knowledge.owner_id == owner_id
    )

    return db.scalar(statement)


def update_knowledge(
    db: Session,
    knowledge_id: int,
    owner_id: int,
    knowledge_data: KnowledgeUpdate
):
    knowledge = get_knowledge_by_id(
        db=db,
        knowledge_id=knowledge_id,
        owner_id=owner_id
    )

    if knowledge is None:
        return None

    knowledge.title = knowledge_data.title
    knowledge.content = knowledge_data.content

    db.commit()
    db.refresh(knowledge)

    return knowledge


def delete_knowledge(
    db: Session,
    knowledge_id: int,
    owner_id: int
):
    knowledge = get_knowledge_by_id(
        db=db,
        knowledge_id=knowledge_id,
        owner_id=owner_id
    )

    if knowledge is None:
        return False

    db.delete(knowledge)
    db.commit()

    return True
