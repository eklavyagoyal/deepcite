from pathlib import Path

import fitz

from app.services.ingestion.pdf_parser import PdfParser


def test_pdf_parser_extracts_page_number(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sample.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Research Copilot PDF fixture")
    doc.save(pdf_path)
    doc.close()

    parsed = PdfParser().parse(str(pdf_path))

    assert parsed.title == "sample"
    assert len(parsed.sections) == 1
    assert parsed.sections[0].page_number == 1
    assert "Research Copilot PDF fixture" in parsed.sections[0].text

