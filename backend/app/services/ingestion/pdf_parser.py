from __future__ import annotations

import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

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
        block_inventory: list[list[dict[str, Any]]] = []

        for page in doc:
            page_blocks = self._extract_page_blocks(page)
            block_inventory.append(page_blocks)
            raw_pages.append(page.get_text("text"))

        repeated_noise = self._detect_repeated_noise(doc, block_inventory)
        extraction_poor_pages: list[int] = []

        for page_index, page_blocks in enumerate(block_inventory):
            kept_blocks = [block for block in page_blocks if block["signature"] not in repeated_noise]
            if not kept_blocks:
                warnings.append(f"Page {page_index + 1} had little or no extractable text.")
                extraction_poor_pages.append(page_index + 1)
                continue

            ordered_blocks = self._order_blocks(kept_blocks)
            page_has_text = False
            for block_index, block in enumerate(ordered_blocks):
                clean_text = self._clean_block_text(block["text"])
                if not clean_text:
                    continue
                page_has_text = True
                sections.append(
                    NormalizedSection(
                        heading_path=[],
                        page_number=page_index + 1,
                        section_label=f"Page {page_index + 1}",
                        text=clean_text,
                        metadata_json={
                            "bbox": [round(value, 2) for value in block["bbox"]],
                            "block_index": block_index,
                            "column_hint": block["column_hint"],
                            "parser": "pdf_blocks",
                        },
                    )
                )

            if not page_has_text:
                warnings.append(f"Page {page_index + 1} had little or no extractable text.")
                extraction_poor_pages.append(page_index + 1)

        raw_text = "\n\n".join(raw_pages)
        cleaned_text = "\n\n".join(section.text for section in sections)
        extraction_quality = len(cleaned_text) / max(len(raw_text), 1)
        source_metadata = {
            "filename": path.name,
            "page_count": len(doc),
            "removed_repeated_blocks": len(repeated_noise),
            "extraction_poor_pages": extraction_poor_pages,
        }

        return NormalizedDocument(
            title=path.stem,
            canonical_location=str(path.resolve()),
            source_metadata=source_metadata,
            raw_text=raw_text,
            cleaned_text=cleaned_text,
            parser_name="pdf_parser",
            extraction_quality=extraction_quality,
            warnings=warnings,
            storage_path=path.resolve(),
            sections=sections,
        )

    def _extract_page_blocks(self, page: fitz.Page) -> list[dict[str, Any]]:
        blocks: list[dict[str, Any]] = []
        for item in page.get_text("blocks"):
            if len(item) < 5:
                continue
            x0, y0, x1, y1, text = item[:5]
            block_type = item[6] if len(item) > 6 else 0
            if block_type != 0:
                continue
            signature = self._normalize_signature(text)
            if not signature:
                continue
            blocks.append(
                {
                    "bbox": (float(x0), float(y0), float(x1), float(y1)),
                    "text": text,
                    "signature": signature,
                    "column_hint": "single",
                }
            )
        return blocks

    def _order_blocks(self, blocks: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if len(blocks) < 2:
            return blocks

        right_blocks = [block for block in blocks if block["bbox"][0] >= 280]
        left_blocks = [block for block in blocks if block["bbox"][0] < 280]
        column_split = len(left_blocks) >= 2 and len(right_blocks) >= 2

        if column_split:
            for block in left_blocks:
                block["column_hint"] = "left"
            for block in right_blocks:
                block["column_hint"] = "right"
            return sorted(left_blocks, key=self._sort_key) + sorted(right_blocks, key=self._sort_key)

        return sorted(blocks, key=self._sort_key)

    def _detect_repeated_noise(self, doc: fitz.Document, page_blocks: list[list[dict[str, Any]]]) -> set[str]:
        signatures: Counter[str] = Counter()
        for page in page_blocks:
            page_seen: set[str] = set()
            for block in page:
                if self._is_header_or_footer_candidate(block["bbox"], page):
                    page_seen.add(block["signature"])
            signatures.update(page_seen)

        threshold = 2 if len(doc) >= 2 else len(doc) + 1
        return {
            signature
            for signature, count in signatures.items()
            if count >= threshold and len(signature.split()) <= 8
        }

    def _is_header_or_footer_candidate(self, bbox: tuple[float, float, float, float], page_blocks: list[dict[str, Any]]) -> bool:
        if not page_blocks:
            return False
        page_bottom = max(block["bbox"][3] for block in page_blocks)
        _, y0, _, y1 = bbox
        return y0 <= 70 or y1 >= page_bottom - 50

    def _sort_key(self, block: dict[str, Any]) -> tuple[float, float]:
        x0, y0, _, _ = block["bbox"]
        return (round(y0, 1), round(x0, 1))

    def _clean_block_text(self, text: str) -> str:
        text = unicodedata.normalize("NFKC", text)
        text = text.replace("\u00ad", "")
        text = re.sub(
            r"[¨\u0308]([AaOoUu])",
            lambda match: {
                "A": "Ä",
                "a": "ä",
                "O": "Ö",
                "o": "ö",
                "U": "Ü",
                "u": "ü",
            }[match.group(1)],
            text,
        )
        text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
        text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
        text = normalize_whitespace(text)
        return text

    def _normalize_signature(self, text: str) -> str:
        text = self._clean_block_text(text).lower()
        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"[^a-z0-9 ]+", "", text)
        return text.strip()

