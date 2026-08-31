"""
Orchestration du lot : ingestion des fichiers puis évaluation.

Les deux phases sont séparées volontairement. L'ingestion persiste le
texte du CV avant toute évaluation, ce qui permet de reprendre un échec
ou de compléter un critère ajouté plus tard sans redemander le fichier.

Chaque candidature est traitée isolément : un échec la marque et le lot
continue.
"""
from __future__ import annotations

import asyncio
import logging
import re
from typing import Any

from agents.evaluator import evaluer
from agents.extractor import extract_from_bytes
from agents.image_extractor import extract_data_from_images
from agents.jd_analyzer import analyze_job_description
from config import settings
from services import repository as repo
from services.file_parser import document_to_images
from services.gemini_client import GeminiClient, GeminiRateLimitError

logger = logging.getLogger(__name__)

_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


async def _texte_du_cv(donnees: bytes, ext: str) -> str:
    if settings.enable_image_extraction:
        images = document_to_images(donnees, ext)
        data = await extract_data_from_images(images)
        texte = (data.get("merged_text") or "").strip()
        if texte:
            return texte
    return extract_from_bytes(donnees, ext)


def _email_du_texte(texte: str) -> str | None:
    m = _EMAIL.search(texte or "")
    return m.group(0).lower() if m else None


# ─── Phase 1 : ingestion ─────────────────────────────────────


async def ingerer(
    job_id: str, fichiers: list[tuple[bytes, str, str]], canal: str = "upload"
) -> dict[str, Any]:
    """
    Extrait le texte de chaque fichier et crée les candidatures manquantes.

    Le dédoublonnage se joue ici : l'e-mail est repéré directement dans le
    texte, sans appel à l'IA, ce qui rend l'opération gratuite et permet
    de reconnaître un doublon avant même de l'évaluer.
    """
    creees, doublons, illisibles = 0, 0, []

    for donnees, ext, nom_fichier in fichiers:
        try:
            texte = await _texte_du_cv(donnees, ext)
        except Exception as e:
            logger.warning("Extraction impossible pour %s : %s", nom_fichier, e)
            illisibles.append({"fichier": nom_fichier, "erreur": str(e)[:300]})
            continue

        if not (texte or "").strip():
            illisibles.append(
                {
                    "fichier": nom_fichier,
                    "erreur": "Aucun texte exploitable (PDF probablement scanné).",
                }
            )
            continue

        cv_hash = repo.hash_fichier(donnees)
        email = _email_du_texte(texte)
        empreinte = repo.empreinte_de(email, cv_hash)

        _, cree = repo.enregistrer_candidature(
            job_id=job_id,
            empreinte=empreinte,
            identite={"nom": None, "email": email, "telephone": None},
            cv_texte=texte,
            cv_hash=cv_hash,
            canal=f"{canal}:{nom_fichier}",
        )
        if cree:
            creees += 1
        else:
            doublons += 1

    return {"creees": creees, "doublons_ignores": doublons, "illisibles": illisibles}


# ─── Phase 2 : évaluation ────────────────────────────────────


async def _evaluer_une(
    cand: dict,
    criteres: list[dict],
    jd_texte: str,
    llm: GeminiClient,
    grille_version: int,
    avec_identite: bool,
) -> None:
    resultat = await evaluer(
        cv_texte=cand.get("cv_texte") or "",
        jd_texte=jd_texte,
        criteres=criteres,
        client=llm,
        avec_identite=avec_identite,
    )
    if not resultat["criteres"]:
        raise RuntimeError("Le modèle n'a renvoyé aucune note exploitable.")
    repo.enregistrer_evaluations(cand, criteres, resultat, grille_version)


async def evaluer_lot(
    job_id: str,
    seulement: list[str] | None = None,
    inclure_completions: bool = True,
) -> dict[str, Any]:
    """
    Évalue les candidatures qui en ont besoin.

    Args:
        seulement:  restreint à ces identifiants de candidature (reprise ciblée).
        inclure_completions: si vrai, complète aussi les candidatures déjà
            évaluées auxquelles il manque un critère ajouté depuis. Seuls les
            critères manquants sont redemandés, jamais le CV entier.
    """
    job = repo.resolve_job(job_id)
    if job is None:
        raise ValueError("Offre introuvable")

    criteres = repo.lire_grille(job_id)
    if not criteres:
        raise ValueError("Cette offre n'a pas encore de grille d'évaluation.")

    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY manquante dans .env")

    grille_version = int(job.get("grille_version") or 1)
    jd_texte = job.get("description") or ""
    llm = GeminiClient()

    # Analyse de la fiche de poste — une fois pour le lot, mise en cache.
    jd_structured: dict[str, Any] = {}
    try:
        jd_structured = await analyze_job_description(jd_texte, llm, cache_key=job_id)
        repo.backend().update_job_structured(job_id, jd_structured)
    except Exception as e:
        logger.warning("Analyse de la fiche de poste indisponible : %s", e)

    etat = repo.classement(job_id)
    par_id = {c["id"]: c for c in repo.backend().list_candidatures(job_id)}

    travail: list[tuple[dict, list[dict], bool]] = []
    for ligne in etat["candidatures"]:
        if seulement and ligne["id"] not in seulement:
            continue
        cand = par_id.get(ligne["id"])
        if cand is None:
            continue

        if ligne["etat"] in (repo.ETAT_EN_ATTENTE, repo.ETAT_ECHEC):
            travail.append((cand, criteres, True))
        elif inclure_completions and ligne["criteres_manquants"]:
            manquants = [c for c in criteres if c["cle"] in ligne["criteres_manquants"]]
            travail.append((cand, manquants, False))

    evaluees, echecs, interrompu = 0, 0, None

    for cand, criteres_a_faire, avec_identite in travail:
        try:
            await _evaluer_une(
                cand, criteres_a_faire, jd_texte, llm, grille_version, avec_identite
            )
            evaluees += 1
        except GeminiRateLimitError as e:
            # Inutile de marteler l'API : on arrête là et on rend compte.
            # Les candidatures déjà traitées sont conservées.
            repo.marquer_echec(cand, f"Quota IA atteint : {e}")
            echecs += 1
            interrompu = str(e)
            break
        except Exception as e:
            logger.warning(
                "Évaluation en échec pour la candidature %s : %s", cand["id"], e
            )
            repo.marquer_echec(cand, str(e))
            echecs += 1

        if len(travail) > 1:
            await asyncio.sleep(settings.openrouter_request_delay)

    return {
        "traitees": len(travail),
        "evaluees": evaluees,
        "echecs": echecs,
        "interrompu": interrompu,
        "jd_structured": jd_structured,
    }
