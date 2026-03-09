from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class NormalizedSection(BaseModel):
    heading_path: list[str] = Field(default_factory=list)
    page_number: int | None = None
    section_label: str | None = None
    text: str
    source_start_offset: int | None = None
    source_end_offset: int | None = None
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class NormalizedDocument(BaseModel):
    title: str | None = None
    canonical_location: str
    source_metadata: dict[str, Any] = Field(default_factory=dict)
    raw_text: str
    cleaned_text: str
    parser_name: str
    extraction_quality: float | None = None
    warnings: list[str] = Field(default_factory=list)
    storage_path: Path | None = None
    sections: list[NormalizedSection] = Field(default_factory=list)

