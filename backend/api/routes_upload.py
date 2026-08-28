from fastapi import APIRouter, File, HTTPException, UploadFile

from config import settings
from services.file_parser import detect_extension
from services.job_resolver import resolve_job
from services.supabase_client import db_service
from store import memory_store

router = APIRouter(prefix="/api/jobs", tags=["upload"])

MAX_BYTES = settings.max_file_size_mb * 1024 * 1024


@router.post("/{job_id}/upload")
async def upload_cvs(job_id: str, files: list[UploadFile] = File(...)):
    job = resolve_job(job_id)
    if not job:
        raise HTTPException(404, "Offre introuvable")
    if not memory_store.get_job(job_id):
        memory_store.register_job(job)

    if len(files) > settings.max_cvs_per_batch:
        raise HTTPException(400, f"Maximum {settings.max_cvs_per_batch} CVs par lot")

    stored: list[tuple[bytes, str]] = []
    for f in files:
        data = await f.read()
        if len(data) > MAX_BYTES:
            raise HTTPException(400, f"Fichier trop volumineux: {f.filename}")
        try:
            ext = detect_extension(f.filename or "cv.pdf", f.content_type)
        except ValueError as e:
            raise HTTPException(400, str(e)) from e
        stored.append((data, ext))

    memory_store.add_uploads(job_id, stored)
    return {"job_id": job_id, "uploaded": len(stored), "message": "CVs enregistrés, lancez /analyze"}
