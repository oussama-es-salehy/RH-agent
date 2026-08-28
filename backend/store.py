"""Stockage en mémoire pour les uploads CV (fichiers) et repli sans PostgreSQL."""
from __future__ import annotations

import uuid
from typing import Any


class MemoryStore:
    def __init__(self):
        self.jobs: dict[str, dict[str, Any]] = {}
        self.candidates: dict[str, list[dict[str, Any]]] = {}
        self.uploads: dict[str, list[tuple[bytes, str]]] = {}

    def register_job(self, job: dict[str, Any]) -> dict[str, Any]:
        job_id = str(job["id"])
        self.jobs[job_id] = job
        self.candidates.setdefault(job_id, [])
        self.uploads.setdefault(job_id, [])
        return job

    def create_job(self, title: str, description: str) -> dict[str, Any]:
        job_id = str(uuid.uuid4())
        job = {
            "id": job_id,
            "title": title,
            "description": description,
            "jd_structured": None,
        }
        return self.register_job(job)

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        return self.jobs.get(job_id)

    def list_jobs(self) -> list[dict[str, Any]]:
        """Retourne toutes les offres en mémoire (plus récentes en premier)."""
        jobs = list(self.jobs.values())
        return sorted(jobs, key=lambda j: j.get("created_at", ""), reverse=True)

    def add_uploads(self, job_id: str, files: list[tuple[bytes, str]]) -> None:
        self.uploads.setdefault(job_id, []).extend(files)

    def set_candidates(self, job_id: str, rows: list[dict[str, Any]]) -> None:
        self.candidates[job_id] = rows

    def list_candidates(self, job_id: str) -> list[dict[str, Any]]:
        return self.candidates.get(job_id, [])

    def get_candidate(self, job_id: str, cand_id: str) -> dict[str, Any] | None:
        for c in self.candidates.get(job_id, []):
            if str(c.get("id")) == cand_id:
                return c
        return None


memory_store = MemoryStore()
