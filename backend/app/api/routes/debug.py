from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db_session
from app.schemas.research import ResearchQueryRequest, RetrievalResult
from app.services.retrieval import RetrievalService


router = APIRouter()
settings = get_settings()
retrieval_service = RetrievalService()


@router.get("/config")
def debug_config() -> dict[str, str | int | bool]:
    return {
        "app_name": settings.app_name,
        "embedding_provider": settings.embedding_provider,
        "llm_provider": settings.llm_provider,
        "embedding_api_configured": bool(settings.embedding_api_key),
        "llm_api_configured": bool(settings.llm_api_key),
        "default_retrieval_top_k": settings.default_retrieval_top_k,
    }


@router.post("/retrieval", response_model=list[RetrievalResult])
def debug_retrieval(
    request: ResearchQueryRequest,
    db: Session = Depends(get_db_session),
) -> list[RetrievalResult]:
    return retrieval_service.retrieve(db, request.question, request.filters, request.top_k)

