import logging
import math
import re
import unicodedata
from collections import Counter
from types import SimpleNamespace
from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import Chunk, Document, DocumentVersion, Source
from app.schemas.research import QueryFilters, RetrievalResult
from app.services.embeddings import EmbeddingService
from app.utils.text import formula_density, is_summary_query, tokenize


class RetrievalService:
    def __init__(self) -> None:
        self.logger = logging.getLogger(__name__)
        self.settings = get_settings()
        self.embeddings = EmbeddingService()

    def retrieve(self, db: Session, question: str, filters: QueryFilters, top_k: int | None = None) -> list[RetrievalResult]:
        query_embedding = self.embeddings.embed_query(question)
        limit = top_k or self.settings.default_retrieval_top_k
        question_tokens = tokenize(question)
        summary_query = is_summary_query(question)

        stmt: Select = (
            select(
                Chunk.id,
                Source.id.label("source_id"),
                Source.source_type,
                Source.title,
                Chunk.content,
                Chunk.display_snippet,
                Chunk.page_number,
                Chunk.heading_path,
                Chunk.metadata_json,
                Chunk.embedding,
                Chunk.content_hash,
                Chunk.chunk_index,
            )
            .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
            .join(Document, DocumentVersion.document_id == Document.id)
            .join(Source, Document.source_id == Source.id)
        )

        if filters.source_types:
            stmt = stmt.where(Source.source_type.in_(filters.source_types))
        if filters.source_ids:
            stmt = stmt.where(Source.id.in_(filters.source_ids))

        rows = db.execute(stmt).all()
        scored_rows = self._rank_rows(rows, query_embedding, question_tokens, summary_query)
        self.logger.info("Ranked %s chunks for question with top_k=%s", len(scored_rows), limit)
        results: list[RetrievalResult] = []
        seen_hashes: set[str] = set()
        page_counts: Counter[tuple[str, int | None]] = Counter()
        for row in scored_rows:
            content_hash = row.content_hash or row.display_snippet
            if content_hash in seen_hashes:
                continue
            page_key = (str(row.source_id), row.page_number)
            if row.page_number is not None and page_counts[page_key] >= 2:
                continue
            seen_hashes.add(content_hash)
            page_counts[page_key] += 1
            results.append(
                RetrievalResult(
                    chunk_id=row.id,
                    source_id=row.source_id,
                    source_type=row.source_type.value if hasattr(row.source_type, "value") else row.source_type,
                    title=row.title,
                    score=float(row.hybrid_score),
                    content=row.content,
                    snippet=row.display_snippet,
                    page_number=row.page_number,
                    heading_path=row.heading_path or [],
                )
            )
            if len(results) >= limit:
                break

        if results:
            debug_rows = [
                f"page={item.page_number} score={item.score:.3f} snippet={item.snippet[:120]}"
                for item in results[: min(5, len(results))]
            ]
            self.logger.info("Top retrievals for '%s': %s", question, " | ".join(debug_rows))
        return results

    def get_chunks_by_ids(self, db: Session, chunk_ids: list[UUID]) -> list[Chunk]:
        if not chunk_ids:
            return []
        stmt = select(Chunk).where(Chunk.id.in_(chunk_ids))
        return list(db.scalars(stmt).all())

    def _rank_rows(
        self,
        rows: list,
        query_embedding: list[float],
        question_tokens: list[str],
        summary_query: bool,
    ) -> list:
        scored_rows = []
        for row in rows:
            vector_score = self._cosine_similarity(query_embedding, row.embedding)
            lexical_score = self._lexical_score(question_tokens, row.content)
            hybrid_score = self._hybrid_score(
                vector_score,
                lexical_score,
                row.source_type,
                row.page_number,
                row.content,
                row.chunk_index,
                summary_query,
            )
            row_data = dict(row._mapping)
            scored_rows.append(
                row_data | {
                    "vector_score": vector_score,
                    "lexical_score": lexical_score,
                    "hybrid_score": hybrid_score,
                }
            )

        page_strength: dict[tuple[str, int | None], float] = {}
        for row in scored_rows:
            if row["page_number"] is None:
                continue
            key = (str(row["source_id"]), row["page_number"])
            page_strength[key] = max(page_strength.get(key, 0.0), row["lexical_score"])

        boosted_rows = []
        for row in scored_rows:
            bonus = 0.0
            if (
                row["page_number"] is not None
                and (row["source_type"].value if hasattr(row["source_type"], "value") else row["source_type"]) == "pdf"
            ):
                bonus = page_strength.get((str(row["source_id"]), row["page_number"]), 0.0) * 0.08
            boosted_rows.append(SimpleNamespace(**{**row, "hybrid_score": row["hybrid_score"] + bonus}))

        return sorted(boosted_rows, key=lambda item: item.hybrid_score, reverse=True)

    def _hybrid_score(
        self,
        vector_score: float,
        lexical_score: float,
        source_type: object,
        page_number: int | None,
        content: str,
        chunk_index: int | None,
        summary_query: bool,
    ) -> float:
        source_value = source_type.value if hasattr(source_type, "value") else source_type
        lexical_weight = 0.6 if source_value == "pdf" else 0.4
        vector_weight = 1.0 - lexical_weight
        page_bonus = 0.03 if source_value == "pdf" and page_number is not None and lexical_score > 0 else 0.0
        score = (vector_score * vector_weight) + (lexical_score * lexical_weight) + page_bonus

        if source_value == "pdf" and summary_query:
            if page_number is not None and page_number <= 2:
                score += 0.22
            if chunk_index is not None and chunk_index <= 4:
                score += 0.12
            score += self._summary_content_bonus(content)
            score -= formula_density(content) * 0.35

        return score

    def _cosine_similarity(self, left: list[float] | None, right: list[float] | None) -> float:
        if left is None or right is None:
            return 0.0
        left_values = list(left)
        right_values = list(right)
        if len(left_values) == 0 or len(right_values) == 0:
            return 0.0
        numerator = sum(a * b for a, b in zip(left_values, right_values, strict=False))
        left_norm = math.sqrt(sum(value * value for value in left_values)) or 1.0
        right_norm = math.sqrt(sum(value * value for value in right_values)) or 1.0
        return numerator / (left_norm * right_norm)

    def _lexical_score(self, question_tokens: list[str], content: str) -> float:
        if not question_tokens:
            return 0.0
        content_tokens = tokenize(content)
        if not content_tokens:
            return 0.0
        content_counts = Counter(content_tokens)
        overlap = sum(min(content_counts[token], 1) for token in question_tokens if token in content_counts)
        numeric_overlap = sum(token.isdigit() for token in question_tokens if token in content_counts)
        denominator = math.sqrt(len(set(question_tokens)) * len(set(content_tokens))) or 1.0
        return (overlap + (numeric_overlap * 0.5)) / denominator

    def _summary_content_bonus(self, content: str) -> float:
        normalized = unicodedata.normalize("NFKC", content).casefold()
        markers = [
            "in diesem versuch",
            "in diesem protokoll",
            "ziel des versuchs",
            "einleitung",
            "zusammenfassung",
            "abstract",
            "introduction",
            "this paper",
            "this report",
            "we investigate",
            "wir untersuchen",
            "wir bestimmen",
        ]
        return 0.18 if any(marker in normalized for marker in markers) else 0.0

