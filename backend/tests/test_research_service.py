from uuid import uuid4

from app.schemas.research import QueryFilters, ResearchQueryRequest
from app.services.answering import StructuredAnswer
from app.services.research_service import ResearchService


class FakeDb:
    def add(self, _obj) -> None:
        return None

    def flush(self) -> None:
        return None

    def commit(self) -> None:
        return None

    def refresh(self, _obj) -> None:
        return None


def test_structured_answer_model_dump_json_serializes_uuid_claims() -> None:
    answer = StructuredAnswer(
        answer_text="A grounded answer",
        support_level="strong",
        claims=[
            {
                "claim_text": "Claim one",
                "citation_chunk_ids": [uuid4()],
            }
        ],
    )

    payload = answer.model_dump(mode="json")

    assert isinstance(payload["claims"][0]["citation_chunk_ids"][0], str)


def test_research_query_request_accepts_empty_filters() -> None:
    request = ResearchQueryRequest(question="What does the source say?", filters=QueryFilters())
    assert request.filters.source_ids == []


def test_query_filters_model_dump_json_serializes_uuid_source_ids() -> None:
    source_id = uuid4()
    request = ResearchQueryRequest(
        question="What does the source say?",
        filters=QueryFilters(source_ids=[source_id]),
    )

    payload = request.filters.model_dump(mode="json")

    assert payload["source_ids"] == [str(source_id)]

