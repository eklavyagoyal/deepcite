from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl


class SourceSummary(BaseModel):
    id: UUID
    source_type: str
    status: str
    title: str | None
    canonical_location: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class SourceDetail(SourceSummary):
    document_id: UUID | None = None
    current_version_id: UUID | None = None


class IngestWebRequest(BaseModel):
    url: HttpUrl
    title_override: str | None = None


class IngestMarkdownRequest(BaseModel):
    path: str
    recursive: bool = True


class IngestionResponse(BaseModel):
    source_id: UUID
    job_id: UUID
    status: Literal["queued", "processing", "completed", "failed"]


class JobResponse(BaseModel):
    id: UUID
    source_id: UUID
    status: str
    progress: int
    warnings_json: list[str] = Field(default_factory=list)
    error_json: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime

