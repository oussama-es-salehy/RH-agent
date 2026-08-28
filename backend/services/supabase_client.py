"""
Client Supabase — base de données principale.
Utilise le SDK supabase-py v2 (PostgREST via API REST).

Compatibilité schéma :
  - Fonctionne avec l'ancien schéma (sans les nouvelles colonnes)
  - Utilise automatiquement les nouvelles colonnes si elles existent (après migration)
  - Toutes les nouvelles données de scoring sont stockées dans scores_domaines
    en attendant la migration ALTER TABLE

Migration recommandée (à exécuter dans Supabase SQL Editor) :
  https://supabase.com/dashboard/project/zdhdxdpacpndalomjmhm/sql/new
  → Voir backend/db/migration_add_scoring_columns.sql
"""
import logging
from typing import Any

from supabase import Client, create_client

from config import settings

logger = logging.getLogger(__name__)

# Colonnes étendues ajoutées par la migration
_EXTENDED_COLS = {
    "telephone", "scores_criteres", "statut", "justification",
    "competences_detectees", "annees_experience", "dernier_diplome",
    "langues_detectees", "ponderations_appliquees",
    "seuil_qualifie", "seuil_rejete", "fallback_mode",
}


class SupabaseService:
    """
    Couche d'accès Supabase pour les tables jobs et candidates.
    Compatible avec l'interface de PostgresService (mêmes méthodes).
    """

    def __init__(self):
        self._client: Client | None = None
        self._connected: bool = False
        self._has_extended_schema: bool = True   # colonnes scoring disponibles (migration v1 appliquée)

    # ─── Connexion ───────────────────────────────────────────────

    @property
    def enabled(self) -> bool:
        return settings.supabase_enabled

    @property
    def ready(self) -> bool:
        return self._connected

    def _get_client(self) -> Client:
        if self._client is None:
            self._client = create_client(settings.supabase_url, settings.supabase_key)
        return self._client

    def _detect_schema(self) -> None:
        """Vérifie que les colonnes scoring sont disponibles (migration v1)."""
        try:
            client = self._get_client()
            client.table("candidates").select("statut").limit(1).execute()
            self._has_extended_schema = True
            logger.info("Schéma complet confirmé — colonnes scoring disponibles")
        except Exception:
            self._has_extended_schema = False
            logger.warning(
                "Colonnes scoring manquantes — mode compat actif. "
                "Exécutez db/migration_add_scoring_columns.sql via Supabase MCP."
            )

    def verify_connection(self) -> bool:
        if not self.enabled:
            self._connected = False
            return False
        try:
            client = self._get_client()
            client.table("jobs").select("id").limit(1).execute()
            self._connected = True
            self._detect_schema()
            logger.info("Supabase connecté : %s", settings.supabase_url)
            return True
        except Exception as e:
            logger.warning("Supabase inaccessible : %s", e)
            self._connected = False
            return False

    # ─── Jobs ────────────────────────────────────────────────────

    def create_job(self, title: str, description: str, jd_structured: dict | None = None) -> dict:
        client = self._get_client()
        payload: dict[str, Any] = {"title": title, "description": description}
        if jd_structured:
            payload["jd_structured"] = jd_structured
        res = client.table("jobs").insert(payload).execute()
        return res.data[0] if res.data else {}

    def get_job(self, job_id: str) -> dict | None:
        client = self._get_client()
        res = client.table("jobs").select("*").eq("id", job_id).limit(1).execute()
        return res.data[0] if res.data else None

    def update_job_structured(self, job_id: str, jd_structured: dict) -> None:
        client = self._get_client()
        client.table("jobs").update({"jd_structured": jd_structured}).eq("id", job_id).execute()

    def list_all_jobs(self) -> list[dict]:
        client = self._get_client()
        res = client.table("jobs").select("*").order("created_at", desc=True).execute()
        return res.data or []

    # ─── Candidates — écriture ───────────────────────────────────

    def save_candidate(self, job_id: str, payload: dict[str, Any]) -> dict:
        """
        Insère un candidat scoré dans Supabase.

        Si le schéma étendu est disponible (après migration), utilise toutes les colonnes.
        Sinon, encode les nouvelles données dans scores_domaines (rétrocompat).
        """
        client = self._get_client()

        score_global = payload.get("score_global", 0)
        statut = payload.get("statut") or _derive_statut(score_global)

        if self._has_extended_schema:
            # ── Schéma complet (après migration) ─────────────────
            row: dict[str, Any] = {
                "job_id": job_id,
                "name":      payload.get("name"),
                "email":     payload.get("email"),
                "telephone": payload.get("telephone"),
                "role":      payload.get("role"),
                "score_global":    score_global,
                "scores_criteres": payload.get("scores_criteres") or {},
                "scores_domaines": payload.get("scores_domaines") or payload.get("scores_criteres") or {},
                "statut":          statut,
                "tag":             payload.get("tag"),
                "recommandation":  payload.get("recommandation"),
                "summary":         payload.get("summary") or payload.get("justification", ""),
                "justification":   payload.get("justification") or payload.get("summary", ""),
                "points_forts":    payload.get("points_forts") or [],
                "points_faibles":  payload.get("points_faibles") or [],
                "competences_detectees":   payload.get("competences_detectees") or [],
                "annees_experience":       payload.get("annees_experience"),
                "dernier_diplome":         payload.get("dernier_diplome", ""),
                "langues_detectees":       payload.get("langues_detectees") or [],
                "ponderations_appliquees": payload.get("ponderations_appliquees") or {},
                "seuil_qualifie":          payload.get("seuil_qualifie", 70),
                "seuil_rejete":            payload.get("seuil_rejete", 50),
                "fallback_mode":           payload.get("fallback_mode", False),
            }
        else:
            # ── Schéma de base — données enrichies dans scores_domaines ─────
            # On emballe toutes les nouvelles données dans le JSONB scores_domaines
            scores_domaines_enrichi = {
                # Scores par critère (données principales)
                **(payload.get("scores_criteres") or payload.get("scores_domaines") or {}),
                # Métadonnées de scoring encodées dans le JSONB
                "_meta": {
                    "statut":                  statut,
                    "justification":           payload.get("justification") or payload.get("summary", ""),
                    "competences_detectees":   payload.get("competences_detectees") or [],
                    "annees_experience":       payload.get("annees_experience"),
                    "dernier_diplome":         payload.get("dernier_diplome", ""),
                    "langues_detectees":       payload.get("langues_detectees") or [],
                    "ponderations_appliquees": payload.get("ponderations_appliquees") or {},
                    "seuil_qualifie":          payload.get("seuil_qualifie", 70),
                    "seuil_rejete":            payload.get("seuil_rejete", 50),
                    "fallback_mode":           payload.get("fallback_mode", False),
                    "telephone":               payload.get("telephone"),
                },
            }
            row = {
                "job_id":          job_id,
                "name":            payload.get("name"),
                "email":           payload.get("email"),
                "role":            payload.get("role"),
                "score_global":    score_global,
                "scores_domaines": scores_domaines_enrichi,
                "tag":             payload.get("tag"),
                "recommandation":  payload.get("recommandation"),
                "summary":         payload.get("summary") or payload.get("justification", ""),
                "points_forts":    payload.get("points_forts") or [],
                "points_faibles":  payload.get("points_faibles") or [],
            }

        res = client.table("candidates").insert(row).execute()
        saved = res.data[0] if res.data else {}
        return _normalize_candidate(saved)

    # ─── Candidates — lecture ────────────────────────────────────

    def list_candidates(self, job_id: str) -> list[dict]:
        """Liste les candidats triés par score décroissant."""
        client = self._get_client()
        res = (
            client.table("candidates")
            .select("*")
            .eq("job_id", job_id)
            .order("score_global", desc=True)
            .execute()
        )
        return [_normalize_candidate(c) for c in (res.data or [])]

    def get_candidate(self, job_id: str, candidate_id: str) -> dict | None:
        client = self._get_client()
        res = (
            client.table("candidates")
            .select("*")
            .eq("job_id", job_id)
            .eq("id", candidate_id)
            .limit(1)
            .execute()
        )
        if not res.data:
            return None
        return _normalize_candidate(res.data[0])


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _derive_statut(score: int) -> str:
    """Calcul du statut depuis le score si non fourni."""
    if score >= 70:
        return "Qualifié"
    if score >= 50:
        return "À revoir"
    return "Rejeté"


def _normalize_candidate(row: dict[str, Any]) -> dict[str, Any]:
    """
    Normalise un enregistrement candidat depuis Supabase.
    Extrait les métadonnées du JSONB scores_domaines si le schéma étendu n'est pas disponible.
    """
    if not row:
        return {}

    result = dict(row)
    scores_domaines = result.get("scores_domaines") or {}
    meta = {}

    # Si les données sont encodées dans _meta (ancien schéma)
    if isinstance(scores_domaines, dict) and "_meta" in scores_domaines:
        meta = scores_domaines.pop("_meta", {})
        result["scores_domaines"] = scores_domaines

    # Reconstruire les champs enrichis depuis le schéma étendu ou _meta
    result.setdefault("scores_criteres", scores_domaines)
    result.setdefault("statut",      meta.get("statut") or _derive_statut(result.get("score_global", 0)))
    result.setdefault("justification", meta.get("justification") or result.get("summary", ""))
    result.setdefault("telephone",   meta.get("telephone"))
    result.setdefault("competences_detectees",   meta.get("competences_detectees") or [])
    result.setdefault("annees_experience",       meta.get("annees_experience"))
    result.setdefault("dernier_diplome",         meta.get("dernier_diplome", ""))
    result.setdefault("langues_detectees",       meta.get("langues_detectees") or [])
    result.setdefault("ponderations_appliquees", meta.get("ponderations_appliquees") or {})
    result.setdefault("seuil_qualifie",          meta.get("seuil_qualifie", 70))
    result.setdefault("seuil_rejete",            meta.get("seuil_rejete", 50))
    result.setdefault("fallback_mode",           meta.get("fallback_mode", False))

    # Garantir les listes
    if isinstance(result.get("points_forts"), str):
        result["points_forts"] = []
    if isinstance(result.get("points_faibles"), str):
        result["points_faibles"] = []

    return result


# Instance singleton
db_service = SupabaseService()
