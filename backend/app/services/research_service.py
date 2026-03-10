import logging
from time import perf_counter

from sqlalchemy.orm import Session

from app.models.entities import Answer, AnswerCitation, Query
from app.schemas.research import ResearchQueryRequest, ResearchQueryResponse
from app.services.answering import AnsweringService
from app.services.citations import CitationService
from app.services.retrieval import RetrievalService


class ResearchService:
    def __init__(self) -> None:
        self.logger = logging.getLogger(__name__)
        self.retrieval = RetrievalService()
        self.answering = AnsweringService()
        self.citations = CitationService()

    def answer_query(self, db: Session, request: ResearchQueryRequest) -> ResearchQueryResponse:
        started = perf_counter()
        retrievals = self.retrieval.retrieve(db, request.question, request.filters, request.top_k)
        structured_answer = self.answering.generate(request.question, retrievals)
        latency_ms = int((perf_counter() - started) * 1000)
        self.logger.info(
            "Answered query in %sms with %s retrievals and support_level=%s",
            latency_ms,
            len(retrievals),
            structured_answer.support_level,
        )
        if retrievals:
            retrieval_debug = [
                {
                    "page": item.page_number,
                    "score": round(item.score, 4),
                    "source_type": item.source_type,
                    "snippet": item.snippet[:180],
                }
                for item in retrievals[: min(5, len(retrievals))]
            ]
            self.logger.info("Retrieval debug for '%s': %s", request.question, retrieval_debug)

        query = Query(
            question=request.question,
            filters_json=request.filters.model_dump(mode="json"),
            retrieval_top_k=request.top_k or len(retrievals) or 0,
            latency_ms=latency_ms,
        )
        db.add(query)
        db.flush()

        answer = Answer(
            query=query,
            answer_text=structured_answer.answer_text,
            support_level=structured_answer.support_level,
            insufficient_evidence=structured_answer.insufficient_evidence,
            conflict_detected=structured_answer.conflict_detected,
            model_name="fallback" if structured_answer.usage_json.get("mode") == "fallback" else None,
            usage_json=structured_answer.usage_json,
            raw_output_json=structured_answer.model_dump(mode="json"),
        )
        db.add(answer)
        db.flush()

        ordered_chunk_ids: list = []
        for claim_index, claim in enumerate(structured_answer.claims):
            for citation_order, chunk_id in enumerate(claim.citation_chunk_ids):
                ordered_chunk_ids.append(chunk_id)
                db.add(
                    AnswerCitation(
                        answer=answer,
                        chunk_id=chunk_id,
                        claim_index=claim_index,
                        citation_order=citation_order,
                        snippet="",
                    )
                )

        citation_views = self.citations.map_chunks(db, ordered_chunk_ids)
        chunk_to_snippet = {citation.chunk_id: citation.snippet for citation in citation_views}
        for citation in answer.citations:
            citation.snippet = chunk_to_snippet.get(citation.chunk_id, "")

        db.commit()
        db.refresh(query)
        db.refresh(answer)

        return ResearchQueryResponse(
            query_id=query.id,
            answer_id=answer.id,
            answer_text=answer.answer_text,
            support_level=answer.support_level.value if hasattr(answer.support_level, "value") else answer.support_level,
            insufficient_evidence=answer.insufficient_evidence,
            conflict_detected=answer.conflict_detected,
            claims=structured_answer.claims,
            citations=citation_views,
            usage_json={"latency_ms": latency_ms, **structured_answer.usage_json},
        )

