from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class QueryFilters(BaseModel):
    source_types: list[str] = Field(default_factory=list)
    source_ids: list[UUID] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class ResearchQueryRequest(BaseModel):
    question: str
    filters: QueryFilters = Field(default_factory=QueryFilters)
    top_k: int | None = None


class CitationView(BaseModel):
    id: UUID | None = None
    chunk_id: UUID
    source_id: UUID
    source_type: str
    source_title: str | None
    canonical_location: str
    heading_path: list[str] = Field(default_factory=list)
    page_number: int | None = None
    snippet: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class AnswerClaim(BaseModel):
    claim_text: str
    citation_chunk_ids: list[UUID] = Field(default_factory=list)


class ResearchQueryResponse(BaseModel):
    query_id: UUID
    answer_id: UUID
    answer_text: str
    support_level: str
    insufficient_evidence: bool
    conflict_detected: bool
    claims: list[AnswerClaim] = Field(default_factory=list)
    citations: list[CitationView] = Field(default_factory=list)
    usage_json: dict[str, Any] = Field(default_factory=dict)


class RetrievalResult(BaseModel):
    chunk_id: UUID
    source_id: UUID
    source_type: str
    title: str | None
    score: float
    content: str
    snippet: str
    page_number: int | None = None
    heading_path: list[str] = Field(default_factory=list)

