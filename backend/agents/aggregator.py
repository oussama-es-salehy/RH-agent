import asyncio
import logging
from typing import Any

from agents.extractor import extract_from_bytes
from agents.image_extractor import extract_data_from_images
from agents.jd_analyzer import analyze_job_description, get_cached_jd
from agents.scoring_config import get_offre_config
from agents.single_shot import analyze_cv_single_shot
from config import settings
from services.file_parser import document_to_images
from services.gemini_client import GeminiClient, GeminiRateLimitError

logger = logging.getLogger(__name__)


async def _get_cv_text(file_bytes: bytes, ext: str) -> str:
    if settings.enable_image_extraction:
        images = document_to_images(file_bytes, ext)
        image_data = await extract_data_from_images(images)
        text = image_data.get("merged_text") or ""
        if text.strip():
            return text
    return extract_from_bytes(file_bytes, ext)


async def _resolve_jd(
    jd_text: str, llm: GeminiClient, cache_key: str | None
) -> dict[str, Any]:
    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY manquante dans .env")
    return await analyze_job_description(jd_text, llm, cache_key=cache_key)


async def _analyze_one_cv(
    file_bytes: bytes,
    ext: str,
    jd_text: str,
    jd_data: dict[str, Any],
    llm: GeminiClient,
    job_title: str | None = None,
) -> dict[str, Any]:
    cv_text = await _get_cv_text(file_bytes, ext)

    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY manquante dans .env")
    # Build a minimal fallback response used when LLM or downstream steps fail
    def _fallback(reason: str, partial: dict[str, Any] | None = None) -> dict[str, Any]:
        config = get_offre_config(job_title)
        criteres = config["criteres"].keys()
        base = {
            "name": "Erreur",
            "score_global": 0,
            "scores_criteres": {nom: 0 for nom in criteres},
            "scores_domaines": {nom: 0 for nom in criteres},
            "statut": "Rejeté",
            "tag": "Insuffisant",
            "recommandation": "Rejeter",
            "summary": f"Fallback scoring — {reason}",
            "justification": f"Fallback scoring — {reason}",
            "points_forts": [],
            "points_faibles": [],
            "competences_detectees": [],
            "annees_experience": None,
            "dernier_diplome": "",
            "langues_detectees": [],
            "ponderations_appliquees": {k: v["poids"] for k, v in config["criteres"].items()},
            "seuil_qualifie": config.get("seuil_qualifie", 70),
            "seuil_rejete": config.get("seuil_rejete", 50),
            "fallback_mode": True,
            "jd_analysis": jd_data,
        }
        if partial:
            base.update(partial)
            # Ensure name exists
            base["name"] = base.get("name") or base.get("nom_complet") or "Candidat"
        return base

    # Analyse: try single-shot first, but degrade gracefully on any error
    if settings.openrouter_single_shot:
        try:
            return await analyze_cv_single_shot(
                cv_text, jd_text, jd_data, llm, job_title=job_title
            )
        except Exception as e:
            logger.warning("single_shot analysis failed, using fallback: %s", e)
            # Attempt to salvage identity and basic fields by running a lightweight parse
            try:
                from agents.cv_parser import parse_cv

                cv_data = await parse_cv(cv_text, llm)
                partial = {
                    "name": cv_data.get("nom_complet") or cv_data.get("name"),
                    "email": cv_data.get("email"),
                    "competences_detectees": cv_data.get("competences", []) or cv_data.get("competences_detectees", []),
                    "annees_experience": cv_data.get("annees_experience"),
                }
                return _fallback(str(e), partial)
            except Exception:
                return _fallback(str(e))

    # Mode multi-appels (legacy) — reste compatible
    from agents.cv_parser import parse_cv
    from agents.scorer import score_candidate
    from agents.summarizer import generate_summary

    try:
        cv_data = await parse_cv(cv_text, llm)
    except Exception as e:
        logger.warning("parse_cv failed, returning fallback: %s", e)
        return _fallback(str(e))

    try:
        score = await score_candidate(cv_data, jd_data, llm)
    except Exception as e:
        logger.warning("score_candidate failed, returning fallback with partial data: %s", e)
        partial = {
            "name": cv_data.get("nom_complet") or cv_data.get("name"),
            "email": cv_data.get("email"),
            "competences_detectees": cv_data.get("competences", []) or cv_data.get("competences_detectees", []),
            "annees_experience": cv_data.get("annees_experience"),
        }
        return _fallback(str(e), partial)

    try:
        summary = await generate_summary(cv_data, score, llm)
    except Exception as e:
        logger.warning("generate_summary failed, proceeding without summary: %s", e)
        summary = ""

    nom = cv_data.get("nom_complet") or cv_data.get("name") or "Candidat"
    return {
        **cv_data,
        **score,
        "summary": summary,
        "name": nom,
        "email": cv_data.get("email"),
        "jd_analysis": jd_data,
        "fallback_mode": False,
    }


async def run_batch(
    files: list[tuple[bytes, str]],
    jd_text: str,
    job_cache_key: str | None = None,
    job_title: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """
    Lance le pipeline de scoring pour un batch de CVs.

    Args:
        files:         Liste de (bytes, extension) pour chaque CV
        jd_text:       Texte brut de la fiche de poste
        job_cache_key: Clé de cache pour éviter de ré-analyser la JD
        job_title:     Titre de l'offre (ex: "Finance", "Développement")
                       Sert à sélectionner les critères pondérés appropriés
    """
    llm = GeminiClient()
    jd_data = await _resolve_jd(jd_text, llm, job_cache_key)

    results: list[dict[str, Any]] = []
    for file_bytes, ext in files:
        try:
            result = await _analyze_one_cv(
                file_bytes, ext, jd_text, jd_data, llm, job_title=job_title
            )
            results.append(result)
        except GeminiRateLimitError:
            raise
        except Exception as e:
            results.append(
                {
                    "name": "Erreur",
                    "score_global": 0,
                    "statut": "Rejeté",
                    "tag": "Insuffisant",
                    "recommandation": "Rejeter",
                    "summary": str(e),
                    "error": str(e),
                }
            )
        if len(files) > 1:
            await asyncio.sleep(settings.openrouter_request_delay)

    return results, jd_data


def jd_from_batch(job_cache_key: str | None, results: list[dict]) -> dict[str, Any]:
    if job_cache_key:
        cached = get_cached_jd(job_cache_key)
        if cached:
            return cached
    for r in results:
        if r.get("jd_analysis"):
            return r["jd_analysis"]
    return {}
