"""Réception des CV. Les fichiers attendent l'analyse, qui en extrait le texte."""
from fastapi import APIRouter, File, HTTPException, UploadFile

from config import settings
from services import repository as repo
from services.file_parser import detect_extension
from store import memory_store

router = APIRouter(prefix="/api/jobs", tags=["upload"])

MAX_BYTES = settings.max_file_size_mb * 1024 * 1024


@router.post("/{job_id}/upload")
async def upload_cvs(job_id: str, files: list[UploadFile] = File(...)):
    if repo.resolve_job(job_id) is None:
        raise HTTPException(404, "Offre introuvable")

    if len(files) > settings.max_cvs_per_batch:
        raise HTTPException(400, f"Maximum {settings.max_cvs_per_batch} CVs par lot")

    recus: list[tuple[bytes, str, str]] = []
    for f in files:
        donnees = await f.read()
        if len(donnees) > MAX_BYTES:
            raise HTTPException(400, f"Fichier trop volumineux : {f.filename}")
        try:
            ext = detect_extension(f.filename or "cv.pdf", f.content_type)
        except ValueError as e:
            raise HTTPException(400, str(e)) from e
        recus.append((donnees, ext, f.filename or "cv"))

    memory_store.add_uploads(job_id, recus)
    return {
        "job_id": job_id,
        "recus": len(recus),
        "message": "CVs en attente — lancez /analyze",
    }
