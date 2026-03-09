from pathlib import Path

import fitz

from app.services.ingestion.base import BaseSourceParser
from app.services.ingestion.models import NormalizedDocument, NormalizedSection
from app.utils.text import normalize_whitespace


class PdfParser(BaseSourceParser):
    def parse(self, location: str) -> NormalizedDocument:
        path = Path(location)
        doc = fitz.open(path)
        sections: list[NormalizedSection] = []
        raw_pages: list[str] = []
        warnings: list[str] = []

        for page_index, page in enumerate(doc):
            raw_text = page.get_text("text")
            clean_text = normalize_whitespace(raw_text)
            raw_pages.append(raw_text)
            if not clean_text:
                warnings.append(f"Page {page_index + 1} had little or no extractable text.")
                continue
            sections.append(
                NormalizedSection(
                    heading_path=[],
                    page_number=page_index + 1,
                    section_label=f"Page {page_index + 1}",
                    text=clean_text,
                )
            )

        raw_text = "\n\n".join(raw_pages)
        cleaned_text = "\n\n".join(section.text for section in sections)
        extraction_quality = len(cleaned_text) / max(len(raw_text), 1)

        return NormalizedDocument(
            title=path.stem,
            canonical_location=str(path.resolve()),
            source_metadata={"filename": path.name, "page_count": len(doc)},
            raw_text=raw_text,
            cleaned_text=cleaned_text,
            parser_name="pdf_parser",
            extraction_quality=extraction_quality,
            warnings=warnings,
            storage_path=path.resolve(),
            sections=sections,
        )

