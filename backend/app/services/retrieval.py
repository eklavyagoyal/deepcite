import logging
from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import Chunk, Document, DocumentVersion, Source
from app.schemas.research import QueryFilters, RetrievalResult
from app.services.embeddings import EmbeddingService


class RetrievalService:
    def __init__(self) -> None:
        self.logger = logging.getLogger(__name__)
        self.settings = get_settings()
        self.embeddings = EmbeddingService()

    def retrieve(self, db: Session, question: str, filters: QueryFilters, top_k: int | None = None) -> list[RetrievalResult]:
        query_embedding = self.embeddings.embed_query(question)
        limit = top_k or self.settings.default_retrieval_top_k

        stmt: Select = (
            select(
                Chunk.id,
                Source.id.label("source_id"),
                Source.source_type,
                Source.title,
                Source.canonical_location,
                Chunk.content,
                Chunk.display_snippet,
                Chunk.page_number,
                Chunk.heading_path,
                Chunk.metadata_json,
                Chunk.embedding.cosine_distance(query_embedding).label("score"),
            )
            .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
            .join(Document, DocumentVersion.document_id == Document.id)
            .join(Source, Document.source_id == Source.id)
        )

        if filters.source_types:
            stmt = stmt.where(Source.source_type.in_(filters.source_types))
        if filters.source_ids:
            stmt = stmt.where(Source.id.in_(filters.source_ids))

        rows = db.execute(stmt.order_by("score").limit(limit)).all()
        self.logger.info("Retrieved %s chunks for question with top_k=%s", len(rows), limit)
        results: list[RetrievalResult] = []
        for row in rows:
            results.append(
                RetrievalResult(
                    chunk_id=row.id,
                    source_id=row.source_id,
                    source_type=row.source_type.value if hasattr(row.source_type, "value") else row.source_type,
                    title=row.title,
                    score=float(row.score),
                    content=row.content,
                    snippet=row.display_snippet,
                    page_number=row.page_number,
                    heading_path=row.heading_path or [],
                )
            )
        return results

    def get_chunks_by_ids(self, db: Session, chunk_ids: list[UUID]) -> list[Chunk]:
        if not chunk_ids:
            return []
        stmt = select(Chunk).where(Chunk.id.in_(chunk_ids))
        return list(db.scalars(stmt).all())

