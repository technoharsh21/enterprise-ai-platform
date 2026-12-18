
from pydantic import BaseModel, Field


class RAGRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000,
        description="Question about your uploaded documents"
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum number of relevant chunks to retrieve"
    )


class RAGSource(BaseModel):
    document_id: int
    document_name: str
    chunk_id: int
    chunk_index: int
    similarity: float


class RAGResponse(BaseModel):
    question: str
    answer: str
    sources: list[RAGSource]
