from uuid import uuid4

from app.schemas.research import RetrievalResult
from app.services.answering import AnsweringService


def test_answering_returns_insufficient_without_retrievals() -> None:
    result = AnsweringService().generate("What does the source say?", [])

    assert result.insufficient_evidence is True
    assert result.support_level == "insufficient"


def test_answering_fallback_links_claims_to_chunks() -> None:
    retrievals = [
        RetrievalResult(
            chunk_id=uuid4(),
            source_id=uuid4(),
            source_type="markdown",
            title="Sample Note",
            score=0.1,
            content="The main claim is that retrieval quality drives grounded answer quality.",
            snippet="The main claim is that retrieval quality drives grounded answer quality.",
            heading_path=["Findings"],
        )
    ]

    result = AnsweringService().generate("What is the main claim?", retrievals)

    assert result.insufficient_evidence is False
    assert len(result.claims) == 1
    assert result.claims[0].citation_chunk_ids == [retrievals[0].chunk_id]


def test_answering_returns_german_insufficient_message_for_german_question() -> None:
    result = AnsweringService().generate("Worum geht es in diesem Dokument?", [])

    assert result.insufficient_evidence is True
    assert "Nicht genug belastbare Evidenz" in result.answer_text

