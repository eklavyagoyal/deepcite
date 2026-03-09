from fastapi import APIRouter

from app.api.routes import debug, health, research, sources


api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(sources.router, prefix="/api/v1/sources", tags=["sources"])
api_router.include_router(research.router, prefix="/api/v1/research", tags=["research"])
api_router.include_router(debug.router, prefix="/api/v1/debug", tags=["debug"])

