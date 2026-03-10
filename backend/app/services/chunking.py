from dataclasses import dataclass

from app.services.ingestion.models import NormalizedDocument, NormalizedSection
from app.utils.text import normalize_whitespace, snippetify, stable_hash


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
        if document.parser_name == "pdf_parser" and document.sections:
            chunks = self._chunk_pdf_document(document.sections)
            if chunks:
                return chunks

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

    def _chunk_pdf_document(self, sections: list[NormalizedSection]) -> list[ChunkRecord]:
        chunks: list[ChunkRecord] = []
        seen_hashes: set[str] = set()
        current_group: list[NormalizedSection] = []

        for section in sections:
            if not section.text.strip():
                continue

            same_page = not current_group or section.page_number == current_group[-1].page_number
            same_column = (
                not current_group
                or section.metadata_json.get("column_hint") == current_group[-1].metadata_json.get("column_hint")
            )
            group_text = self._compose_group_text(current_group + [section])
            if same_page and same_column and len(group_text) <= self.max_chars:
                current_group.append(section)
                continue

            self._append_pdf_group(chunks, current_group, seen_hashes)
            current_group = [section]

        self._append_pdf_group(chunks, current_group, seen_hashes)
        return chunks

    def _append_pdf_group(
        self,
        chunks: list[ChunkRecord],
        group: list[NormalizedSection],
        seen_hashes: set[str],
    ) -> None:
        if not group:
            return

        text = self._compose_group_text(group)
        for piece in self._chunk_free_text(text):
            content = normalize_whitespace(piece)
            if not content:
                continue
            content_hash = stable_hash(content)
            if content_hash in seen_hashes:
                continue
            seen_hashes.add(content_hash)
            first = group[0]
            last = group[-1]
            chunks.append(
                ChunkRecord(
                    chunk_index=len(chunks),
                    heading_path=first.heading_path,
                    page_number=first.page_number,
                    section_label=first.section_label,
                    source_start_offset=first.source_start_offset,
                    source_end_offset=last.source_end_offset,
                    content=content,
                    display_snippet=snippetify(content),
                    metadata_json={
                        **first.metadata_json,
                        "block_span": [
                            first.metadata_json.get("block_index"),
                            last.metadata_json.get("block_index"),
                        ],
                    },
                )
            )

    def _compose_group_text(self, group: list[NormalizedSection]) -> str:
        return "\n\n".join(section.text.strip() for section in group if section.text.strip())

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

