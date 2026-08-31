"""
Stockage en mémoire — repli quand Supabase n'est pas configuré, et
tampon des fichiers uploadés en attente d'analyse.

Expose exactement les mêmes méthodes que SupabaseService pour que
services/repository.py puisse basculer de l'un à l'autre sans que les
routes aient à connaître le backend utilisé.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any


def _maintenant() -> str:
    return datetime.now(timezone.utc).isoformat()


def _nouvel_id() -> str:
    return str(uuid.uuid4())


class MemoryStore:
    def __init__(self) -> None:
        self.jobs: dict[str, dict[str, Any]] = {}
        self.criteres: dict[str, dict[str, Any]] = {}       # critere_id -> critère
        self.candidatures: dict[str, dict[str, Any]] = {}   # cand_id    -> candidature
        self.evaluations: dict[tuple[str, str], dict[str, Any]] = {}
        # Fichiers reçus, en attente d'extraction : job_id -> [(bytes, ext, nom)]
        self.uploads: dict[str, list[tuple[bytes, str, str]]] = {}

    @property
    def ready(self) -> bool:
        return True

    # ─── Offres ──────────────────────────────────────────────

    def create_job(self, title: str, description: str, seuil: int = 70) -> dict:
        job = {
            "id": _nouvel_id(),
            "title": title,
            "description": description,
            "jd_structured": None,
            "seuil": seuil,
            "grille_version": 1,
            "created_at": _maintenant(),
        }
        self.jobs[job["id"]] = job
        return job

    def register_job(self, job: dict[str, Any]) -> dict:
        """Met en cache une offre lue depuis Supabase (utilisée par les uploads)."""
        self.jobs[str(job["id"])] = job
        return job

    def get_job(self, job_id: str) -> dict | None:
        return self.jobs.get(job_id)

    def list_jobs(self) -> list[dict]:
        return sorted(
            self.jobs.values(), key=lambda j: j.get("created_at", ""), reverse=True
        )

    def update_job(self, job_id: str, champs: dict[str, Any]) -> dict | None:
        job = self.jobs.get(job_id)
        if job is None:
            return None
        job.update(champs)
        return job

    def update_job_structured(self, job_id: str, jd_structured: dict) -> None:
        self.update_job(job_id, {"jd_structured": jd_structured})

    # ─── Grille ──────────────────────────────────────────────

    def list_criteres(self, job_id: str, tous: bool = False) -> list[dict]:
        items = [c for c in self.criteres.values() if c["job_id"] == job_id]
        if not tous:
            items = [c for c in items if c["actif"]]
        return sorted(items, key=lambda c: c["ordre"])

    def insert_critere(self, job_id: str, critere: dict[str, Any]) -> dict:
        row = {
            "id": _nouvel_id(),
            "job_id": job_id,
            "actif": True,
            "desactive_le": None,
            "created_at": _maintenant(),
            **critere,
        }
        self.criteres[row["id"]] = row
        return row

    def update_critere(self, critere_id: str, champs: dict[str, Any]) -> dict | None:
        c = self.criteres.get(critere_id)
        if c is None:
            return None
        c.update(champs)
        return c

    def desactiver_critere(self, critere_id: str) -> dict | None:
        return self.update_critere(
            critere_id, {"actif": False, "desactive_le": _maintenant()}
        )

    # ─── Candidatures ────────────────────────────────────────

    def trouver_candidature(self, job_id: str, empreinte: str) -> dict | None:
        for c in self.candidatures.values():
            if c["job_id"] == job_id and c["empreinte"] == empreinte:
                return c
        return None

    def insert_candidature(self, row: dict[str, Any]) -> dict:
        item = {"id": _nouvel_id(), "created_at": _maintenant(), **row}
        self.candidatures[item["id"]] = item
        return item

    def update_candidature(self, cand_id: str, champs: dict[str, Any]) -> dict | None:
        c = self.candidatures.get(cand_id)
        if c is None:
            return None
        c.update(champs)
        return c

    def list_candidatures(self, job_id: str) -> list[dict]:
        items = [c for c in self.candidatures.values() if c["job_id"] == job_id]
        return sorted(items, key=lambda c: c.get("created_at", ""))

    def get_candidature(self, job_id: str, cand_id: str) -> dict | None:
        c = self.candidatures.get(cand_id)
        return c if c and c["job_id"] == job_id else None

    # ─── Évaluations ─────────────────────────────────────────

    def upsert_evaluations(self, lignes: list[dict[str, Any]]) -> None:
        for ligne in lignes:
            cle = (ligne["candidature_id"], ligne["critere_id"])
            existant = self.evaluations.get(cle, {})
            self.evaluations[cle] = {
                "id": existant.get("id") or _nouvel_id(),
                **ligne,
            }

    def list_evaluations(self, candidature_ids: list[str]) -> list[dict]:
        ids = set(candidature_ids)
        return [e for e in self.evaluations.values() if e["candidature_id"] in ids]

    # ─── Fichiers en attente ─────────────────────────────────

    def add_uploads(self, job_id: str, fichiers: list[tuple[bytes, str, str]]) -> None:
        self.uploads.setdefault(job_id, []).extend(fichiers)

    def prendre_uploads(self, job_id: str) -> list[tuple[bytes, str, str]]:
        """Retire et retourne les fichiers en attente : ils sont consommés une fois."""
        return self.uploads.pop(job_id, [])


memory_store = MemoryStore()
