"""Application factory (importable without environment variables set)."""
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.config.database import create_client, init_indexes, ping
from app.config.settings import Settings, get_settings
from app.routes import (
    applications, auth, candidates, jobs, recruiters, resumes, saved_jobs, simulator, system,
)
from app.services.ai.base import AIService, AIServiceError
from app.services.ai.factory import build_ai_service

log = logging.getLogger("talentbridge")


def create_app(db: Optional[Database] = None, ai: Optional[AIService] = None,
               settings: Optional[Settings] = None) -> FastAPI:
    settings = settings or get_settings()
    if len(settings.jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET must be set (>= 32 characters). See .env.example.")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        client = None
        if getattr(app.state, "db", None) is None:
            if not settings.mongodb_db.strip():
                raise RuntimeError("Set MONGODB_DB or DATABASE_NAME explicitly before startup.")
            client = create_client(settings.mongodb_uri)
            app.state.db = client[settings.mongodb_db]
            if not ping(app.state.db):
                raise RuntimeError("Cannot connect to MongoDB. Check MONGODB_URI and Atlas network access.")
        init_indexes(app.state.db)
        log.info("Database ready: %s", settings.mongodb_db)
        yield
        if client:
            client.close()

    from fastapi import Depends
    from app.limits import limit
    app = FastAPI(
        openapi_url=None if settings.environment in ("atlas","production") else "/openapi.json",
        title=settings.app_name, version=settings.app_version, lifespan=lifespan,
        description=("REST API for TalentBridge AI. Use **Authorize** (top right) with a registered "
                     "email/password to call protected endpoints."),
    )
    app.state.db = db
    app.state.ai = ai or build_ai_service(settings)
    app.dependency_overrides[get_settings] = lambda: settings

    app.add_middleware(
        CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=False,
        allow_methods=["*"], allow_headers=["*"],
    )

    @app.middleware("http")
    async def response_policy(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = "frame-ancestors 'none'"
        response.headers["Referrer-Policy"] = "no-referrer"
        if not request.url.path.startswith("/portal/assets/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    from fastapi.exceptions import RequestValidationError
    @app.exception_handler(RequestValidationError)
    async def clean_errors(request: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content={"detail":[{"loc":list(e["loc"]),"type":e["type"],"msg":e["msg"]} for e in exc.errors()]})

    @app.exception_handler(AIServiceError)
    async def _ai_error(_: Request, exc: AIServiceError):
        return JSONResponse(status_code=502, content={"detail": str(exc)})

    @app.exception_handler(DuplicateKeyError)
    async def _dup(_: Request, exc: DuplicateKeyError):
        return JSONResponse(status_code=409, content={"detail": "Duplicate record"})

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception):
        log.exception("Unhandled error")
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    from app.routes import agents, passport, defense, inbox
    for module in (inbox, defense, passport, agents, system, auth, candidates, recruiters, jobs, applications, saved_jobs, resumes, simulator):
        app.include_router(module.router, dependencies=[Depends(limit)] if module in (auth, agents, inbox) else [])
    from pathlib import Path
    from fastapi.staticfiles import StaticFiles
    ui = Path(__file__).resolve().parents[1] / "web"
    if (ui / "index.html").is_file():
        app.mount("/portal", StaticFiles(directory=ui, html=True), name="portal")
    return app
