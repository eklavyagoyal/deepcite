from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.schemas.research import CitationView, ResearchQueryRequest, ResearchQueryResponse, RetrievalResult
from app.services.citations import CitationService
from app.services.research_service import ResearchService
from app.services.retrieval import RetrievalService


router = APIRouter()
research_service = ResearchService()
retrieval_service = RetrievalService()
citation_service = CitationService()


@router.post("/query", response_model=ResearchQueryResponse)
def query_library(
    request: ResearchQueryRequest,
    db: Session = Depends(get_db_session),
) -> ResearchQueryResponse:
    return research_service.answer_query(db, request)


@router.post("/retrieve", response_model=list[RetrievalResult])
def retrieve_only(
    request: ResearchQueryRequest,
    db: Session = Depends(get_db_session),
) -> list[RetrievalResult]:
    return retrieval_service.retrieve(db, request.question, request.filters, request.top_k)


@router.get("/citations/{citation_id}", response_model=CitationView)
def get_citation(
    citation_id: UUID,
    db: Session = Depends(get_db_session),
) -> CitationView:
    citation = citation_service.get_citation(db, citation_id)
    if citation is None:
        raise HTTPException(status_code=404, detail="Citation not found.")
    return citation
