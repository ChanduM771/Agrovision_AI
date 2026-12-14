"""Semantic search endpoint for curated disease knowledge."""

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field, field_validator
from starlette.concurrency import run_in_threadpool

from ai.knowledge import search_knowledge

router = APIRouter(prefix="/api/knowledge", tags=["Knowledge"])


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    crop: Optional[str] = Field(default=None, max_length=80)
    disease: Optional[str] = Field(default=None, max_length=120)
    limit: int = Field(default=5, ge=1, le=10)

    @field_validator("query")
    @classmethod
    def strip_query(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Search query cannot be blank.")
        return value


@router.post("/search")
async def search_disease_knowledge(request: KnowledgeSearchRequest):
    results = await run_in_threadpool(
        search_knowledge,
        request.query,
        request.crop,
        request.disease,
        request.limit,
    )
    return {
        "results": results,
        "ordering": "cosine distance ascending (lower is more similar)",
    }
