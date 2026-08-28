"""Recherche d'offre sans appeler PostgreSQL si non connecté."""
from typing import Any

from services.supabase_client import db_service
from store import memory_store


def resolve_job(job_id: str) -> dict[str, Any] | None:
    job = memory_store.get_job(job_id)
    if job:
        return job
    if not db_service.ready:
        return None
    job = db_service.get_job(job_id)
    if job:
        memory_store.register_job(job)
    return job
