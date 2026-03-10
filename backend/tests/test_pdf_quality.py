from pathlib import Path
from uuid import uuid4

from app.schemas.research import RetrievalResult
from app.services.answering import AnsweringService
from app.services.chunking import ChunkingService
from app.services.ingestion.pdf_parser import PdfParser
from app.services.retrieval import RetrievalService
from app.utils.text import tokenize
from tests.fixtures.pdf_fixtures import create_clean_text_pdf, create_two_column_pdf


def test_pdf_parser_removes_repeated_header_footer_noise(tmp_path: Path) -> None:
    pdf_path = create_clean_text_pdf(tmp_path)

    parsed = PdfParser().parse(str(pdf_path))

    assert parsed.source_metadata["page_count"] == 2
    assert parsed.cleaned_text.count("DeepCite Fixture Header") <= 1
    assert "retrieval quality matters more than prompt wording" in parsed.cleaned_text.lower()
    assert "retrieval hit rate of 0.82" in parsed.cleaned_text


def test_pdf_parser_preserves_two_column_reading_order(tmp_path: Path) -> None:
    pdf_path = create_two_column_pdf(tmp_path)

    parsed = PdfParser().parse(str(pdf_path))
    text = parsed.cleaned_text

    assert "Left column introduction." in text
    assert "Right column findings." in text
    assert text.index("Left column introduction.") < text.index("Right column findings.")


def test_pdf_chunking_keeps_page_context_and_deduplicates_header_noise(tmp_path: Path) -> None:
    pdf_path = create_clean_text_pdf(tmp_path)
    parsed = PdfParser().parse(str(pdf_path))

    chunks = ChunkingService(max_chars=280, overlap_chars=40).chunk_document(parsed)

    assert chunks
    assert all(chunk.page_number in {1, 2} for chunk in chunks)
    assert sum("DeepCite Fixture Header" in chunk.content for chunk in chunks) <= 1
    assert any("retrieval quality matters more than prompt wording" in chunk.content.lower() for chunk in chunks)


def test_pdf_retrieval_prefers_fact_bearing_page() -> None:
    retrieval_service = RetrievalService()
    question_tokens = tokenize("What retrieval hit rate did the paper report?")

    page1_score = retrieval_service._lexical_score(
        question_tokens,
        "The paper concludes that retrieval quality matters more than prompt wording.",
    )
    page2_score = retrieval_service._lexical_score(
        question_tokens,
        "The evaluation section reports a retrieval hit rate of 0.82 on the benchmark set.",
    )

    assert page2_score > page1_score


def test_pdf_fallback_answer_synthesizes_instead_of_echoing_duplicates() -> None:
    retrievals = [
        RetrievalResult(
            chunk_id=uuid4(),
            source_id=uuid4(),
            source_type="pdf",
            title="Fixture PDF",
            score=0.05,
            content="The evaluation section reports a retrieval hit rate of 0.82 on the benchmark set.",
            snippet="The evaluation section reports a retrieval hit rate of 0.82 on the benchmark set.",
            page_number=2,
        ),
        RetrievalResult(
            chunk_id=uuid4(),
            source_id=uuid4(),
            source_type="pdf",
            title="Fixture PDF",
            score=0.06,
            content="Duplicate snippets reduce answer quality and should be suppressed before synthesis.",
            snippet="Duplicate snippets reduce answer quality and should be suppressed before synthesis.",
            page_number=2,
        ),
    ]

    answer = AnsweringService().generate("Summarize the evaluation findings.", retrievals)

    assert "0.82" in answer.answer_text
    assert "duplicate snippets" in answer.answer_text.lower()
    assert len(answer.claims) >= 1
