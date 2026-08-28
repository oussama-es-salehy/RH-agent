import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes_analyze import router as analyze_router
from api.routes_results import router as results_router
from api.routes_upload import router as upload_router
from services.supabase_client import db_service

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Agentic CV Analyzer",
    description="Pipeline agentique d'analyse de CVs — FEKRA Group",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(results_router)
app.include_router(upload_router)
app.include_router(analyze_router)


@app.on_event("startup")
async def startup():
    if not db_service.enabled:
        logger.warning(
            "Supabase non configuré (SUPABASE_URL / SUPABASE_KEY manquants) "
            "— mode mémoire uniquement"
        )
        return

    if db_service.verify_connection():
        logger.info("✅ Supabase connecté — base de données active")
    else:
        logger.warning(
            "⚠️  Supabase inaccessible — mode mémoire. "
            "Vérifiez SUPABASE_URL et SUPABASE_KEY dans .env"
        )


@app.get("/health")
async def health():
    from config import settings
    mode = (
        "supabase"    if db_service.ready else
        "memory"      if not db_service.enabled else
        "unavailable"
    )
    return {
        "status": "ok",
        "database": mode,
        "supabase_url": settings.supabase_url if db_service.ready else None,
        "extended_schema": db_service._has_extended_schema if db_service.ready else False,
    }
