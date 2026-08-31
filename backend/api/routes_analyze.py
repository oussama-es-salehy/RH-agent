"""
Analyse d'un lot et reprises.

Aucune évaluation ne part automatiquement à la suite d'un changement de
grille : la réévaluation est toujours une action explicite du recruteur,
avec le nombre d'appels annoncé avant.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from agents.aggregator import evaluer_lot, ingerer
from services import repository as repo
from store import memory_store

router = APIRouter(prefix="/api/jobs", tags=["analyse"])


class ReevaluationIn(BaseModel):
    """Ce que le recruteur demande de reprendre."""

    candidatures: list[str] | None = None   # ciblage explicite
    echecs: bool = True                     # reprendre les évaluations en panne
    completions: bool = True                # combler les critères ajoutés depuis


@router.post("/{job_id}/analyze")
async def analyze_job(job_id: str):
    """Ingère les fichiers en attente puis évalue ce qui doit l'être."""
    if repo.resolve_job(job_id) is None:
        raise HTTPException(404, "Offre introuvable")
    if not repo.lire_grille(job_id):
        raise HTTPException(
            400,
            "Cette offre n'a pas encore de grille d'évaluation. "
            "Définissez ses critères avant de lancer l'analyse.",
        )

    fichiers = memory_store.prendre_uploads(job_id)
    ingestion = {"creees": 0, "doublons_ignores": 0, "illisibles": []}
    if fichiers:
        ingestion = await ingerer(job_id, fichiers)

    try:
        lot = await evaluer_lot(job_id)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except RuntimeError as e:
        raise HTTPException(502, str(e)) from e

    return {"job_id": job_id, "ingestion": ingestion, "evaluation": lot}


@router.post("/{job_id}/reevaluer")
async def reevaluer(job_id: str, body: ReevaluationIn):
    """
    Reprend les évaluations en échec et comble les critères manquants.

    Une candidature déjà évaluée à qui il manque un critère ajouté après
    coup ne repasse pas entièrement : seul le critère manquant est demandé.
    """
    if repo.resolve_job(job_id) is None:
        raise HTTPException(404, "Offre introuvable")

    try:
        lot = await evaluer_lot(
            job_id,
            seulement=body.candidatures,
            inclure_completions=body.completions,
        )
    except ValueError as e:
        raise HTTPException(400, str(e)) from e

    return {"job_id": job_id, "evaluation": lot, "impact": repo.impact(job_id)}
