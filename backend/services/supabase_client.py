"""
Client Supabase — stockage principal (SDK supabase-py v2, PostgREST).

Une seule règle traverse ce fichier : aucun score global n'est jamais
écrit. On persiste la grille, les candidatures et les notes brutes ;
le score est recalculé à la lecture par services/scoring.py.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from supabase import Client, create_client

from config import settings

logger = logging.getLogger(__name__)


def _maintenant() -> str:
    return datetime.now(timezone.utc).isoformat()


class SupabaseService:
    def __init__(self) -> None:
        self._client: Client | None = None
        self._connected: bool = False

    # ─── Connexion ───────────────────────────────────────────

    @property
    def enabled(self) -> bool:
        return settings.supabase_enabled

    @property
    def ready(self) -> bool:
        return self._connected

    def _c(self) -> Client:
        if self._client is None:
            self._client = create_client(settings.supabase_url, settings.supabase_key)
        return self._client

    def verify_connection(self) -> bool:
        if not self.enabled:
            self._connected = False
            return False
        try:
            self._c().table("job_criteres").select("id").limit(1).execute()
            self._connected = True
            logger.info("Supabase connecté : %s", settings.supabase_url)
            return True
        except Exception as e:
            logger.warning(
                "Supabase inaccessible ou schéma non migré (%s). "
                "Exécutez backend/db/schema.sql dans l'éditeur SQL Supabase.",
                e,
            )
            self._connected = False
            return False

    # ─── Offres ──────────────────────────────────────────────

    def create_job(self, title: str, description: str, seuil: int = 70) -> dict:
        res = (
            self._c()
            .table("jobs")
            .insert({"title": title, "description": description, "seuil": seuil})
            .execute()
        )
        return res.data[0] if res.data else {}

    def get_job(self, job_id: str) -> dict | None:
        res = self._c().table("jobs").select("*").eq("id", job_id).limit(1).execute()
        return res.data[0] if res.data else None

    def list_jobs(self) -> list[dict]:
        res = self._c().table("jobs").select("*").order("created_at", desc=True).execute()
        return res.data or []

    def update_job(self, job_id: str, champs: dict[str, Any]) -> dict | None:
        res = self._c().table("jobs").update(champs).eq("id", job_id).execute()
        return res.data[0] if res.data else None

    def update_job_structured(self, job_id: str, jd_structured: dict) -> None:
        self._c().table("jobs").update({"jd_structured": jd_structured}).eq(
            "id", job_id
        ).execute()

    # ─── Grille ──────────────────────────────────────────────

    def list_criteres(self, job_id: str, tous: bool = False) -> list[dict]:
        q = self._c().table("job_criteres").select("*").eq("job_id", job_id)
        if not tous:
            q = q.eq("actif", True)
        res = q.order("ordre").execute()
        return res.data or []

    def insert_critere(self, job_id: str, critere: dict[str, Any]) -> dict:
        row = {"job_id": job_id, **critere}
        res = self._c().table("job_criteres").insert(row).execute()
        return res.data[0] if res.data else {}

    def update_critere(self, critere_id: str, champs: dict[str, Any]) -> dict | None:
        res = (
            self._c().table("job_criteres").update(champs).eq("id", critere_id).execute()
        )
        return res.data[0] if res.data else None

    def desactiver_critere(self, critere_id: str) -> dict | None:
        return self.update_critere(
            critere_id, {"actif": False, "desactive_le": _maintenant()}
        )

    # ─── Candidatures ────────────────────────────────────────

    def trouver_candidature(self, job_id: str, empreinte: str) -> dict | None:
        res = (
            self._c()
            .table("candidatures")
            .select("*")
            .eq("job_id", job_id)
            .eq("empreinte", empreinte)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def insert_candidature(self, row: dict[str, Any]) -> dict:
        res = self._c().table("candidatures").insert(row).execute()
        return res.data[0] if res.data else {}

    def update_candidature(self, cand_id: str, champs: dict[str, Any]) -> dict | None:
        res = (
            self._c().table("candidatures").update(champs).eq("id", cand_id).execute()
        )
        return res.data[0] if res.data else None

    def list_candidatures(self, job_id: str) -> list[dict]:
        res = (
            self._c()
            .table("candidatures")
            .select("*")
            .eq("job_id", job_id)
            .order("created_at")
            .execute()
        )
        return res.data or []

    def get_candidature(self, job_id: str, cand_id: str) -> dict | None:
        res = (
            self._c()
            .table("candidatures")
            .select("*")
            .eq("job_id", job_id)
            .eq("id", cand_id)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    # ─── Évaluations ─────────────────────────────────────────

    def upsert_evaluations(self, lignes: list[dict[str, Any]]) -> None:
        if not lignes:
            return
        self._c().table("evaluations").upsert(
            lignes, on_conflict="candidature_id,critere_id"
        ).execute()

    def list_evaluations(self, candidature_ids: list[str]) -> list[dict]:
        if not candidature_ids:
            return []
        res = (
            self._c()
            .table("evaluations")
            .select("*")
            .in_("candidature_id", candidature_ids)
            .execute()
        )
        return res.data or []


db_service = SupabaseService()
