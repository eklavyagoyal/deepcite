from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import AnswerCitation, Chunk, Document, DocumentVersion, Source
from app.schemas.research import CitationView


class CitationService:
    def map_chunks(self, db: Session, chunk_ids: list[UUID]) -> list[CitationView]:
        if not chunk_ids:
            return []

        stmt = (
            select(
                Chunk.id,
                Source.id.label("source_id"),
                Source.source_type,
                Source.title,
                Source.canonical_location,
                Chunk.heading_path,
                Chunk.page_number,
                Chunk.display_snippet,
                Chunk.metadata_json,
            )
            .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
            .join(Document, DocumentVersion.document_id == Document.id)
            .join(Source, Document.source_id == Source.id)
            .where(Chunk.id.in_(chunk_ids))
        )

        rows = db.execute(stmt).all()
        by_id = {}
        for row in rows:
            by_id[row.id] = CitationView(
                chunk_id=row.id,
                source_id=row.source_id,
                source_type=row.source_type.value if hasattr(row.source_type, "value") else row.source_type,
                source_title=row.title,
                canonical_location=row.canonical_location,
                heading_path=row.heading_path or [],
                page_number=row.page_number,
                snippet=row.display_snippet,
                metadata_json=row.metadata_json or {},
            )

        return [by_id[chunk_id] for chunk_id in chunk_ids if chunk_id in by_id]

    def get_citation(self, db: Session, citation_id: UUID) -> CitationView | None:
        stmt = (
            select(
                AnswerCitation.id.label("citation_id"),
                Chunk.id,
                Source.id.label("source_id"),
                Source.source_type,
                Source.title,
                Source.canonical_location,
                Chunk.heading_path,
                Chunk.page_number,
                AnswerCitation.snippet,
                Chunk.metadata_json,
            )
            .join(Chunk, AnswerCitation.chunk_id == Chunk.id)
            .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
            .join(Document, DocumentVersion.document_id == Document.id)
            .join(Source, Document.source_id == Source.id)
            .where(AnswerCitation.id == citation_id)
        )
        row = db.execute(stmt).first()
        if row is None:
            return None
        return CitationView(
            id=row.citation_id,
            chunk_id=row.id,
            source_id=row.source_id,
            source_type=row.source_type.value if hasattr(row.source_type, "value") else row.source_type,
            source_title=row.title,
            canonical_location=row.canonical_location,
            heading_path=row.heading_path or [],
            page_number=row.page_number,
            snippet=row.snippet,
            metadata_json=row.metadata_json or {},
        )

