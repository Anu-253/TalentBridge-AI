from fastapi import APIRouter, Depends, HTTPException, Request
from pymongo.database import Database

from app.config.database import get_db, ping
from app.config.settings import Settings, get_settings
from app.routes.deps import get_ai
from app.services.ai.base import AIService

router = APIRouter(tags=["System"])


@router.get("/", summary="API root")
def root(settings: Settings = Depends(get_settings)):
    return {"name": settings.app_name, "version": settings.app_version, "docs": "/docs", "health": "/health"}


@router.get("/health", summary="Health check (includes a MongoDB ping)")
def health(db: Database = Depends(get_db), settings: Settings = Depends(get_settings)):
    if not ping(db):
        raise HTTPException(status_code=503, detail="Database unreachable")
    return {"status": "ok", "database": "connected", "environment": settings.environment}


@router.get("/ai/status", summary="Which AI provider is active and how scoring is configured")
def ai_status(ai: AIService = Depends(get_ai), settings: Settings = Depends(get_settings)):
    local = ai.provider_name == "tfidf-sklearn"
    return {
        "provider": ai.provider_name,
        "mlConnected": ai.ml_connected,
        "note": ("Deterministic mock: keyword matching + provisional scoring formula. "
                 "No machine-learning model is connected.") if not ai.ml_connected
                else "Local TF-IDF skill similarity and weighted matching." if local else "Remote AI service configured via AI_SERVICE_URL.",
        "scoring": {
            "weights": {"required": settings.score_weight_required,
                        "preferred": settings.score_weight_preferred,
                        "experience": settings.score_weight_experience},
            "status": "experimental ML" if local else "provisional",
            "skillSimilarityPercent": 10 if local else None,
        },
    }
