import uuid

from fastapi import APIRouter, HTTPException

from agents.aggregator import jd_from_batch, run_batch
from config import settings
from services.gemini_client import GeminiRateLimitError
from services.job_resolver import resolve_job
from services.supabase_client import db_service
from store import memory_store

router = APIRouter(prefix="/api/jobs", tags=["analyze"])


@router.post("/{job_id}/analyze")
async def analyze_job(job_id: str):
    job = resolve_job(job_id)
    if not job:
        raise HTTPException(404, "Offre introuvable")
    if not memory_store.get_job(job_id):
        memory_store.register_job(job)

    files = memory_store.uploads.get(job_id, [])
    if not files:
        raise HTTPException(400, "Aucun CV uploadé pour cette offre")

    if not settings.gemini_api_key:
        raise HTTPException(400, "GEMINI_API_KEY manquante dans .env")

    jd_text = job.get("description") or ""
    # Transmettre le titre de l'offre pour sélectionner les bons critères pondérés
    job_title = job.get("title") or ""

    try:
        results, jd_structured = await run_batch(
            files,
            jd_text,
            job_cache_key=job_id,
            job_title=job_title,
        )
    except GeminiRateLimitError as e:
        raise HTTPException(
            429,
            detail=str(e),
            headers={"Retry-After": str(int(settings.openrouter_retry_delay * 4))},
        ) from e
    except RuntimeError as e:
        raise HTTPException(502, detail=str(e)) from e

    if not jd_structured:
        jd_structured = jd_from_batch(job_id, results)

    if db_service.ready:
        db_service.update_job_structured(job_id, jd_structured)

    saved: list[dict] = []
    for r in results:
        cand_id = str(uuid.uuid4())
        row = {
            "id": cand_id,
            "job_id": job_id,
            # Identité
            "name": r.get("name") or r.get("nom_complet"),
            "email": r.get("email"),
            "telephone": r.get("telephone"),
            "role": r.get("role"),
            # Scoring structuré
            "score_global": r.get("score_global", 0),
            "scores_criteres": r.get("scores_criteres", {}),
            "scores_domaines": r.get("scores_domaines", {}),
            "statut": r.get("statut", "Rejeté"),
            "tag": r.get("tag"),
            "recommandation": r.get("recommandation"),
            # Détails qualitatifs
            "summary": r.get("summary") or r.get("justification", ""),
            "justification": r.get("justification") or r.get("summary", ""),
            "points_forts": r.get("points_forts", []),
            "points_faibles": r.get("points_faibles", []),
            # Enrichissement CV
            "competences_detectees": r.get("competences_detectees", []),
            "annees_experience": r.get("annees_experience"),
            "dernier_diplome": r.get("dernier_diplome", ""),
            "langues_detectees": r.get("langues_detectees", []),
            # Méta scoring
            "ponderations_appliquees": r.get("ponderations_appliquees", {}),
            "seuil_qualifie": r.get("seuil_qualifie", 70),
            "seuil_rejete": r.get("seuil_rejete", 50),
            "fallback_mode": r.get("fallback_mode", False),
            "cv_raw": None,
        }
        if db_service.ready:
            db_row = db_service.save_candidate(
                job_id, {k: v for k, v in row.items() if k != "id"}
            )
            row["id"] = db_row.get("id", cand_id)
        saved.append(row)

    memory_store.set_candidates(job_id, saved)
    return {
        "job_id": job_id,
        "job_title": job_title,
        "analyzed": len(saved),
        "jd_structured": jd_structured,
        "candidates": saved,
    }
