import csv
import io

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from models.job import JobCreate
from services.job_resolver import resolve_job
from services.postgres_client import db_service
from store import memory_store

router = APIRouter(prefix="/api/jobs", tags=["results"])


@router.get("")
def list_jobs():
    """Liste toutes les offres d'emploi (depuis Supabase ou mémoire)."""
    if db_service.ready:
        jobs = db_service.list_all_jobs()
        # Synchroniser avec la mémoire locale pour les routes analyze
        for job in jobs:
            memory_store.register_job(job)
        return jobs
    return memory_store.list_jobs()


@router.post("")
def create_job(body: JobCreate):
    if db_service.ready:
        job = db_service.create_job(body.title, body.description)
        memory_store.register_job(job)
    else:
        job = memory_store.create_job(body.title, body.description)
    return job


@router.get("/{job_id}")
def get_job(job_id: str):
    """Récupère une offre par son ID."""
    job = resolve_job(job_id)
    if not job:
        raise HTTPException(404, "Offre introuvable")
    return job



@router.get("/{job_id}/results")
def get_results(job_id: str):
    job = resolve_job(job_id)
    if not job:
        raise HTTPException(404, "Offre introuvable")

    candidates = (
        db_service.list_candidates(job_id)
        if db_service.ready
        else memory_store.list_candidates(job_id)
    )
    if db_service.ready and not candidates:
        candidates = memory_store.list_candidates(job_id)

    scores = [c.get("score_global") or 0 for c in candidates]
    avg = sum(scores) / len(scores) if scores else 0

    # Métriques basées sur les statuts pondérés par offre
    qualifies = sum(1 for c in candidates if c.get("statut") == "Qualifié")
    a_revoir = sum(1 for c in candidates if c.get("statut") == "À revoir")
    rejetes = sum(1 for c in candidates if c.get("statut") == "Rejeté")

    # Compat legacy (seuils fixes pour compatibilité frontend existant)
    compatible = sum(1 for s in scores if s > 75)
    a_rejeter_legacy = sum(1 for s in scores if s < 50)

    return {
        "job": job,
        "metrics": {
            "total": len(candidates),
            "score_moyen": round(avg, 1),
            # Métriques statut (basées sur les seuils par offre)
            "qualifies": qualifies,
            "a_revoir": a_revoir,
            "rejetes": rejetes,
            # Legacy compat
            "compatibles": compatible,
            "a_rejeter": a_rejeter_legacy,
        },
        "candidates": candidates,
    }


@router.get("/{job_id}/results/{cand_id}")
def get_candidate_detail(job_id: str, cand_id: str):
    cand = (
        db_service.get_candidate(job_id, cand_id)
        if db_service.ready
        else memory_store.get_candidate(job_id, cand_id)
    )
    if not cand:
        cand = memory_store.get_candidate(job_id, cand_id)
    if not cand:
        raise HTTPException(404, "Candidat introuvable")
    return cand


@router.get("/{job_id}/export")
def export_csv(job_id: str):
    data = get_results(job_id)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "name", "email", "telephone", "score_global", "statut",
        "tag", "recommandation", "dernier_diplome", "annees_experience",
        "langues", "competences", "justification",
    ])
    for c in data["candidates"]:
        writer.writerow([
            c.get("name"),
            c.get("email"),
            c.get("telephone"),
            c.get("score_global"),
            c.get("statut"),
            c.get("tag"),
            c.get("recommandation"),
            c.get("dernier_diplome"),
            c.get("annees_experience"),
            ", ".join(c.get("langues_detectees") or []),
            ", ".join(c.get("competences_detectees") or []),
            c.get("justification") or c.get("summary"),
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=job_{job_id}_results.csv"},
    )
