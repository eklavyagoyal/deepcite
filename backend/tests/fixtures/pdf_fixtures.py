from __future__ import annotations

from pathlib import Path

import fitz


def create_clean_text_pdf(target_dir: Path) -> Path:
    pdf_path = target_dir / "clean_text_fixture.pdf"
    doc = fitz.open()

    page1 = doc.new_page()
    _insert_header_footer(page1, "DeepCite Fixture Header", "1")
    page1.insert_textbox(
        fitz.Rect(72, 96, 520, 680),
        (
            "Project Atlas studies retrieval quality in grounded question answering.\n\n"
            "The paper concludes that retrieval quality matters more than prompt wording for answer trustworthiness. "
            "It recommends preserving citations at the page level so users can inspect evidence directly."
        ),
        fontsize=11,
        fontname="helv",
    )

    page2 = doc.new_page()
    _insert_header_footer(page2, "DeepCite Fixture Header", "2")
    page2.insert_textbox(
        fitz.Rect(72, 96, 520, 680),
        (
            "The evaluation section reports a retrieval hit rate of 0.82 on the benchmark set.\n\n"
            "It also notes that duplicate snippets reduce answer quality and should be suppressed before synthesis."
        ),
        fontsize=11,
        fontname="helv",
    )

    doc.save(pdf_path)
    doc.close()
    return pdf_path


def create_two_column_pdf(target_dir: Path) -> Path:
    pdf_path = target_dir / "two_column_fixture.pdf"
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    _insert_header_footer(page, "DeepCite Two Column Header", "1")

    left_rect = fitz.Rect(60, 100, 275, 720)
    right_rect = fitz.Rect(320, 100, 535, 720)

    page.insert_textbox(
        left_rect,
        (
            "Left column introduction.\n\n"
            "The system should read the entire left column before moving to the right column. "
            "This section explains that chunk boundaries should follow semantic blocks."
        ),
        fontsize=11,
        fontname="helv",
    )
    page.insert_textbox(
        right_rect,
        (
            "Right column findings.\n\n"
            "The study found that duplicate snippets harm grounded answers. "
            "It also found that page-local evidence should be kept together during retrieval."
        ),
        fontsize=11,
        fontname="helv",
    )

    doc.save(pdf_path)
    doc.close()
    return pdf_path


def _insert_header_footer(page: fitz.Page, header_text: str, page_number: str) -> None:
    page.insert_text((72, 40), header_text, fontsize=10, fontname="helv")
    page.insert_text((290, 805), page_number, fontsize=10, fontname="helv")
