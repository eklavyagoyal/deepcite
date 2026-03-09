from pathlib import Path

from app.services.ingestion.base import BaseSourceParser
from app.services.ingestion.models import NormalizedDocument, NormalizedSection
from app.utils.text import normalize_whitespace


class MarkdownParser(BaseSourceParser):
    def parse(self, location: str) -> NormalizedDocument:
        path = Path(location)
        raw_text = path.read_text(encoding="utf-8")
        cleaned_text = normalize_whitespace(raw_text)

        sections: list[NormalizedSection] = []
        heading_path: list[str] = []
        buffer: list[str] = []

        def flush_buffer() -> None:
            if not buffer:
                return
            text = normalize_whitespace("\n".join(buffer))
            if text:
                sections.append(
                    NormalizedSection(
                        heading_path=list(heading_path),
                        section_label=heading_path[-1] if heading_path else None,
                        text=text,
                    )
                )
            buffer.clear()

        for line in raw_text.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                flush_buffer()
                level = len(stripped) - len(stripped.lstrip("#"))
                title = stripped[level:].strip()
                heading_path[:] = heading_path[: max(level - 1, 0)]
                heading_path.append(title)
                continue
            buffer.append(line)

        flush_buffer()
        if not sections and cleaned_text:
            sections.append(NormalizedSection(text=cleaned_text))

        return NormalizedDocument(
            title=path.stem,
            canonical_location=str(path.resolve()),
            source_metadata={"filename": path.name, "relative_path": path.name},
            raw_text=raw_text,
            cleaned_text=cleaned_text,
            parser_name="markdown_parser",
            extraction_quality=1.0 if cleaned_text else 0.0,
            warnings=[],
            storage_path=path.resolve(),
            sections=sections,
        )

