"""Offres, classement et fiches candidat — lecture seule côté scoring."""
import csv
import io

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from models.job import JobCreate
from services import repository as repo

router = APIRouter(prefix="/api/jobs", tags=["offres"])


@router.get("")
def list_jobs():
    return repo.list_jobs()


@router.post("")
def create_job(body: JobCreate):
    """Crée l'offre et pose sa grille dans le même geste."""
    return repo.creer_offre(body.title, body.description, body.criteres, body.seuil)


@router.get("/{job_id}")
def get_job(job_id: str):
    job = repo.resolve_job(job_id)
    if job is None:
        raise HTTPException(404, "Offre introuvable")
    return job


@router.get("/{job_id}/results")
def get_results(job_id: str):
    """
    Classement recalculé à la lecture depuis les notes brutes et les poids
    courants. Aucun score n'est lu depuis un cache : il n'y en a pas.
    """
    if repo.resolve_job(job_id) is None:
        raise HTTPException(404, "Offre introuvable")
    return repo.classement(job_id)


@router.get("/{job_id}/results/{cand_id}")
def get_candidate_detail(job_id: str, cand_id: str):
    """
    Décomposition d'une note, critère par critère.

    Reste accessible pour un dossier sous le seuil ou en échec : c'est ce
    qui permet d'expliquer pourquoi un candidat n'a pas été retenu.
    """
    detail = repo.fiche(job_id, cand_id)
    if detail is None:
        raise HTTPException(404, "Candidature introuvable")
    return detail


@router.get("/{job_id}/export")
def export_csv(job_id: str):
    data = get_results(job_id)
    criteres = data["criteres"]

    sortie = io.StringIO()
    w = csv.writer(sortie)
    w.writerow(
        ["nom", "email", "telephone", "etat", "score", "statut"]
        + [f"{c['libelle']} (/100)" for c in criteres]
        + ["criteres_manquants", "derniere_erreur"]
    )
    for c in data["candidatures"]:
        notes = {d["cle"]: d["note"] for d in c["detail"]}
        w.writerow(
            [
                c.get("nom"),
                c.get("email"),
                c.get("telephone"),
                c.get("etat"),
                c.get("score"),
                c.get("statut"),
            ]
            + [notes.get(cr["cle"], "") for cr in criteres]
            + [
                ", ".join(c.get("criteres_manquants") or []),
                c.get("derniere_erreur") or "",
            ]
        )
    sortie.seek(0)
    return StreamingResponse(
        iter([sortie.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=offre_{job_id}.csv"},
    )
