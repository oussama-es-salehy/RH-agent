"""
Configuration de la grille — les seules routes autorisées à l'écrire.

L'IA n'a aucun accès ici : elle reçoit la grille en paramètre et rend des
notes. Le recruteur décide de ce qui compte et de combien ça compte.

Deux familles d'opérations, volontairement distinctes :
  - /poids et /seuil : gratuites, effet immédiat, aucune réévaluation ;
  - /grille (PUT)    : peut ajouter ou reformuler un critère, et rend
                       alors compte de l'impact sans rien déclencher.
"""
from fastapi import APIRouter, HTTPException

from agents.grille_templates import lister_modeles
from models.job import GrilleIn, PoidsIn, SeuilIn
from services import repository as repo
from services import scoring

router = APIRouter(tags=["grille"])


@router.get("/api/grille/modeles")
def modeles():
    """Grilles pré-remplies proposées à la création d'une offre."""
    return {"modeles": lister_modeles(), "echelle": scoring.ANCRAGES}


def _grille_payload(job_id: str) -> dict:
    job = repo.resolve_job(job_id)
    if job is None:
        raise HTTPException(404, "Offre introuvable")
    criteres = repo.lire_grille(job_id)
    return {
        "job_id": job_id,
        "seuil": int(job.get("seuil") or 70),
        "grille_version": int(job.get("grille_version") or 1),
        "criteres": criteres,
        "pourcentages": {
            cle: round(p, 1) for cle, p in scoring.pourcentages(criteres).items()
        },
        "impact": repo.impact(job_id),
    }


@router.get("/api/jobs/{job_id}/grille")
def lire(job_id: str):
    return _grille_payload(job_id)


@router.put("/api/jobs/{job_id}/grille")
def remplacer(job_id: str, body: GrilleIn):
    """
    Pose la grille complète.

    Ne réévalue rien : si des candidatures se retrouvent sans note pour un
    critère ajouté, la réponse le signale et l'action reste au recruteur.
    """
    if repo.resolve_job(job_id) is None:
        raise HTTPException(404, "Offre introuvable")
    try:
        resultat = repo.remplacer_grille(job_id, body.criteres, body.seuil)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return {**_grille_payload(job_id), "impact": resultat["impact"]}


@router.patch("/api/jobs/{job_id}/poids")
def poids(job_id: str, body: PoidsIn):
    """
    Change les pondérations. Gratuit : aucune évaluation n'est relue ni
    réécrite, le classement se réordonne au prochain affichage.
    """
    if repo.resolve_job(job_id) is None:
        raise HTTPException(404, "Offre introuvable")
    repo.definir_poids(job_id, body.poids)
    return _grille_payload(job_id)


@router.patch("/api/jobs/{job_id}/seuil")
def seuil(job_id: str, body: SeuilIn):
    """Change le seuil. Gratuit : le statut est déduit à la lecture."""
    if repo.resolve_job(job_id) is None:
        raise HTTPException(404, "Offre introuvable")
    repo.definir_seuil(job_id, body.seuil)
    return _grille_payload(job_id)
