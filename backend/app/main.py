import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging

configure_logging()
logger = logging.getLogger("deepcite.startup")
settings = get_settings()

app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router)


@app.on_event("startup")
def _log_provider_config() -> None:
    if settings.embedding_api_key:
        logger.info(
            "Embedding provider: %s via %s (dim=%d)",
            settings.embedding_model,
            settings.embedding_api_base,
            settings.embedding_dimension,
        )
    else:
        logger.warning(
            "EMBEDDING_API_KEY is empty — using deterministic hash embeddings (not suitable for production)"
        )

    if settings.llm_api_key:
        logger.info("LLM provider: %s via %s", settings.llm_model, settings.llm_api_base)
    else:
        logger.warning(
            "LLM_API_KEY is empty — using extractive fallback answers (no LLM synthesis)"
        )

