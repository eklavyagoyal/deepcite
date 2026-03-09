from dataclasses import dataclass

from app.services.ingestion.models import NormalizedDocument, NormalizedSection
from app.utils.text import snippetify


@dataclass
class ChunkRecord:
    chunk_index: int
    heading_path: list[str]
    page_number: int | None
    section_label: str | None
    source_start_offset: int | None
    source_end_offset: int | None
    content: str
    display_snippet: str
    metadata_json: dict


class ChunkingService:
    def __init__(self, max_chars: int = 1200, overlap_chars: int = 120) -> None:
        self.max_chars = max_chars
        self.overlap_chars = overlap_chars

    def chunk_document(self, document: NormalizedDocument) -> list[ChunkRecord]:
        chunks: list[ChunkRecord] = []
        chunk_index = 0

        for section in document.sections:
            chunks.extend(self._chunk_section(section, chunk_index))
            chunk_index = len(chunks)

        if chunks:
            return chunks

        fallback = self._chunk_free_text(document.cleaned_text)
        return [
            ChunkRecord(
                chunk_index=index,
                heading_path=[],
                page_number=None,
                section_label=None,
                source_start_offset=None,
                source_end_offset=None,
                content=text,
                display_snippet=snippetify(text),
                metadata_json={},
            )
            for index, text in enumerate(fallback)
        ]

    def _chunk_section(self, section: NormalizedSection, start_index: int) -> list[ChunkRecord]:
        texts = self._chunk_free_text(section.text)
        chunks: list[ChunkRecord] = []
        for offset, text in enumerate(texts):
            chunks.append(
                ChunkRecord(
                    chunk_index=start_index + offset,
                    heading_path=section.heading_path,
                    page_number=section.page_number,
                    section_label=section.section_label,
                    source_start_offset=section.source_start_offset,
                    source_end_offset=section.source_end_offset,
                    content=text,
                    display_snippet=snippetify(text),
                    metadata_json=section.metadata_json,
                )
            )
        return chunks

    def _chunk_free_text(self, text: str) -> list[str]:
        paragraphs = [paragraph.strip() for paragraph in text.split("\n\n") if paragraph.strip()]
        if not paragraphs:
            return []

        chunks: list[str] = []
        current = ""
        for paragraph in paragraphs:
            candidate = paragraph if not current else f"{current}\n\n{paragraph}"
            if len(candidate) <= self.max_chars:
                current = candidate
                continue

            if current:
                chunks.append(current)
                overlap = current[-self.overlap_chars :] if self.overlap_chars else ""
                current = f"{overlap}\n\n{paragraph}".strip()
            else:
                chunks.extend(self._hard_split(paragraph))

        if current:
            chunks.append(current)

        return chunks

    def _hard_split(self, text: str) -> list[str]:
        if len(text) <= self.max_chars:
            return [text]

        parts: list[str] = []
        cursor = 0
        while cursor < len(text):
            end = min(cursor + self.max_chars, len(text))
            parts.append(text[cursor:end].strip())
            cursor = max(end - self.overlap_chars, cursor + 1)
        return [part for part in parts if part]

