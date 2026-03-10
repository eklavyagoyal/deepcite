from __future__ import annotations

import logging
from pathlib import Path
import shutil
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import AnswerCitation, Chunk, Document, DocumentVersion, IngestionJob, JobStatus, Source, SourceStatus, SourceType
from app.schemas.source import JobResponse, SourceDetail, SourceSummary
from app.services.chunking import ChunkingService
from app.services.embeddings import EmbeddingService
from app.services.ingestion.markdown_parser import MarkdownParser
from app.services.ingestion.models import NormalizedDocument, NormalizedSection
from app.services.ingestion.pdf_parser import PdfParser
from app.services.ingestion.web_parser import WebParser
from app.utils.text import stable_hash


class SourceService:
    def __init__(self) -> None:
        self.logger = logging.getLogger(__name__)
        self.settings = get_settings()
        self.chunking = ChunkingService()
        self.embeddings = EmbeddingService()
        self.pdf_parser = PdfParser()
        self.web_parser = WebParser()
        self.markdown_parser = MarkdownParser()

    def list_sources(self, db: Session) -> list[SourceSummary]:
        items = db.scalars(select(Source).order_by(Source.updated_at.desc())).all()
        return [self._to_summary(item) for item in items]

    def get_source(self, db: Session, source_id: UUID) -> SourceDetail:
        source = db.get(Source, source_id)
        if source is None:
            raise ValueError("Source not found.")

        document = source.document
        return SourceDetail(
            **self._to_summary(source).model_dump(),
            document_id=document.id if document else None,
            current_version_id=document.current_version_id if document else None,
        )

    def get_job(self, db: Session, job_id: UUID) -> JobResponse:
        job = db.get(IngestionJob, job_id)
        if job is None:
            raise ValueError("Job not found.")
        return JobResponse.model_validate(job, from_attributes=True)

    def create_pdf_source(self, db: Session, upload: UploadFile) -> tuple[Source, IngestionJob]:
        uploads_dir = self.settings.data_dir / "uploads"
        uploads_dir.mkdir(parents=True, exist_ok=True)

        destination = uploads_dir / upload.filename
        with destination.open("wb") as buffer:
            shutil.copyfileobj(upload.file, buffer)
        checksum = stable_hash(destination.read_bytes().hex())

        source = Source(
            source_type=SourceType.pdf,
            status=SourceStatus.pending,
            title=Path(upload.filename).stem,
            canonical_location=str(destination.resolve()),
            metadata_json={"filename": upload.filename},
            checksum=checksum,
        )
        job = IngestionJob(source=source, status=JobStatus.queued, progress=0)
        db.add_all([source, job])
        db.commit()
        db.refresh(source)
        db.refresh(job)
        return source, job

    def create_web_source(self, db: Session, url: str, title_override: str | None = None) -> tuple[Source, IngestionJob]:
        source = Source(
            source_type=SourceType.web,
            status=SourceStatus.pending,
            title=title_override,
            canonical_location=url,
            metadata_json={"title_override": title_override} if title_override else {},
            checksum=stable_hash(url),
        )
        job = IngestionJob(source=source, status=JobStatus.queued, progress=0)
        db.add_all([source, job])
        db.commit()
        db.refresh(source)
        db.refresh(job)
        return source, job

    def create_markdown_source(self, db: Session, path: str) -> tuple[Source, IngestionJob]:
        source = Source(
            source_type=SourceType.markdown,
            status=SourceStatus.pending,
            title=Path(path).stem,
            canonical_location=str(Path(path).expanduser().resolve()),
            metadata_json={},
            checksum=stable_hash(str(Path(path).expanduser().resolve())),
        )
        job = IngestionJob(source=source, status=JobStatus.queued, progress=0)
        db.add_all([source, job])
        db.commit()
        db.refresh(source)
        db.refresh(job)
        return source, job

    def create_markdown_upload_source(self, db: Session, upload: UploadFile) -> tuple[Source, IngestionJob]:
        uploads_dir = self.settings.data_dir / "markdown_uploads"
        uploads_dir.mkdir(parents=True, exist_ok=True)

        filename = upload.filename or "uploaded-note.md"
        destination = uploads_dir / filename
        with destination.open("wb") as buffer:
            shutil.copyfileobj(upload.file, buffer)
        checksum = stable_hash(destination.read_text(encoding="utf-8", errors="ignore"))

        source = Source(
            source_type=SourceType.markdown,
            status=SourceStatus.pending,
            title=Path(filename).stem,
            canonical_location=str(destination.resolve()),
            metadata_json={"filename": filename, "upload_type": "markdown_file"},
            checksum=checksum,
        )
        job = IngestionJob(source=source, status=JobStatus.queued, progress=0)
        db.add_all([source, job])
        db.commit()
        db.refresh(source)
        db.refresh(job)
        return source, job

    def process_source(self, db: Session, job_id: UUID) -> None:
        job = db.get(IngestionJob, job_id)
        if job is None:
            return
        source = job.source
        try:
            self.logger.info("Starting ingestion job %s for source %s (%s)", job.id, source.id, source.source_type.value)
            job.status = JobStatus.processing
            job.progress = 10
            source.status = SourceStatus.processing
            db.commit()

            normalized = self._parse_source(source)
            job.progress = 40
            db.commit()

            document = source.document or Document(source=source, latest_title=normalized.title)
            if source.document is None:
                db.add(document)
                db.flush()

            version_number = len(document.versions) + 1
            version = DocumentVersion(
                document=document,
                version_number=version_number,
                checksum=stable_hash(normalized.cleaned_text),
                raw_text=normalized.raw_text,
                cleaned_text=normalized.cleaned_text,
                parser_name=normalized.parser_name,
                extraction_quality=normalized.extraction_quality,
                storage_path=str(normalized.storage_path) if normalized.storage_path else None,
                metadata_json=normalized.source_metadata,
            )
            db.add(version)
            db.flush()

            chunks = self.chunking.chunk_document(normalized)
            embeddings = self.embeddings.embed_texts([chunk.content for chunk in chunks])
            for index, chunk in enumerate(chunks):
                db.add(
                    Chunk(
                        document_version=version,
                        chunk_index=index,
                        heading_path=chunk.heading_path,
                        page_number=chunk.page_number,
                        section_label=chunk.section_label,
                        source_start_offset=chunk.source_start_offset,
                        source_end_offset=chunk.source_end_offset,
                        content=chunk.content,
                        display_snippet=chunk.display_snippet,
                        content_hash=stable_hash(chunk.content),
                        embedding_model=self.settings.embedding_model,
                        embedding=embeddings[index],
                        metadata_json=chunk.metadata_json,
                    )
                )

            document.current_version = version
            document.current_version_id = version.id
            document.latest_title = normalized.title
            document.metadata_json = normalized.source_metadata
            source.title = normalized.title or source.title
            source.metadata_json = {**source.metadata_json, **normalized.source_metadata, "warnings": normalized.warnings}
            source.checksum = version.checksum
            source.status = SourceStatus.ready
            job.status = JobStatus.completed
            job.progress = 100
            job.warnings_json = normalized.warnings
            db.commit()
            self.logger.info("Completed ingestion job %s with %s chunks", job.id, len(chunks))
        except Exception as exc:  # noqa: BLE001
            job.status = JobStatus.failed
            job.error_json = {"message": str(exc)}
            source.status = SourceStatus.failed
            db.commit()
            self.logger.exception("Failed ingestion job %s", job.id)
            raise

    def delete_source(self, db: Session, source_id: UUID) -> None:
        source = db.get(Source, source_id)
        if source is None:
            raise ValueError("Source not found.")
        chunk_ids = list(
            db.scalars(
                select(Chunk.id)
                .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
                .join(Document, DocumentVersion.document_id == Document.id)
                .where(Document.source_id == source_id)
            ).all()
        )
        if chunk_ids:
            db.execute(delete(AnswerCitation).where(AnswerCitation.chunk_id.in_(chunk_ids)))
        db.delete(source)
        db.commit()

    def create_reingest_job(self, db: Session, source_id: UUID) -> IngestionJob:
        source = db.get(Source, source_id)
        if source is None:
            raise ValueError("Source not found.")
        source.status = SourceStatus.pending
        job = IngestionJob(source=source, status=JobStatus.queued, progress=0)
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    def _parse_source(self, source: Source) -> NormalizedDocument:
        if source.source_type == SourceType.pdf:
            return self.pdf_parser.parse(source.canonical_location)
        if source.source_type == SourceType.web:
            return self.web_parser.parse(source.canonical_location)
        return self._parse_markdown_path(source.canonical_location)

    def _parse_markdown_path(self, location: str) -> NormalizedDocument:
        path = Path(location)
        if path.is_file():
            return self.markdown_parser.parse(str(path))

        sections: list[NormalizedSection] = []
        warnings: list[str] = []
        raw_parts: list[str] = []
        files = sorted(path.rglob("*.md"))
        for markdown_file in files:
            try:
                parsed = self.markdown_parser.parse(str(markdown_file))
                raw_parts.append(parsed.raw_text)
                sections.extend(
                    [
                        NormalizedSection(
                            heading_path=[markdown_file.name, *section.heading_path],
                            section_label=section.section_label or markdown_file.name,
                            text=section.text,
                            metadata_json={"file": str(markdown_file.relative_to(path)), **section.metadata_json},
                        )
                        for section in parsed.sections
                    ]
                )
            except Exception as exc:  # noqa: BLE001
                warnings.append(f"Failed to parse {markdown_file.name}: {exc}")

        cleaned_text = "\n\n".join(section.text for section in sections)
        return NormalizedDocument(
            title=path.name,
            canonical_location=str(path.resolve()),
            source_metadata={"folder": path.name, "file_count": len(files)},
            raw_text="\n\n".join(raw_parts),
            cleaned_text=cleaned_text,
            parser_name="markdown_folder_parser",
            extraction_quality=1.0 if cleaned_text else 0.0,
            warnings=warnings,
            storage_path=path.resolve(),
            sections=sections,
        )

    def _to_summary(self, source: Source) -> SourceSummary:
        return SourceSummary.model_validate(source, from_attributes=True)

