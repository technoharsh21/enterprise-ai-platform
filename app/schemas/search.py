
from pydantic import BaseModel, Field


class SemanticSearchRequest(BaseModel):
    query: str = Field(
        min_length=1,
        max_length=2000,
        description="Search question or phrase"
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum number of relevant chunks"
    )


class SemanticSearchResult(BaseModel):
    chunk_id: int
    document_id: int
    document_name: str
    chunk_index: int
    content: str
    distance: float
    similarity: float


class SemanticSearchResponse(BaseModel):
    query: str
    total_results: int
    results: list[SemanticSearchResult]


class HybridSearchResult(BaseModel):
    chunk_id: int
    document_id: int
    document_name: str
    chunk_index: int
    content: str

    distance: float | None = None
    similarity: float | None = None
    keyword_score: float | None = None

    rrf_score: float


class HybridSearchResponse(BaseModel):
    query: str
    total_results: int
    results: list[HybridSearchResult]
