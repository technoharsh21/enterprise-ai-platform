
from math import ceil

from sqlalchemy import func, select


def paginate(
    db,
    model,
    skip: int = 0,
    limit: int = 10,
    where_clause=None
):
    total_statement = select(func.count()).select_from(model)

    items_statement = (
        select(model)
        .order_by(model.id)
        .offset(skip)
        .limit(limit)
    )

    if where_clause is not None:
        total_statement = total_statement.where(where_clause)
        items_statement = items_statement.where(where_clause)

    total = db.scalar(total_statement) or 0
    items = db.scalars(items_statement).all()

    total_pages = ceil(total / limit) if total > 0 else 0
    current_page = (skip // limit) + 1

    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "total_pages": total_pages,
        "current_page": current_page,
        "has_next": current_page < total_pages,
        "has_previous": skip > 0,
        "items": items
    }
