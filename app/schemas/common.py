from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    total: int
    skip: int
    limit: int
    total_pages: int
    current_page: int
    has_next: bool
    has_previous: bool
    items: list[T]