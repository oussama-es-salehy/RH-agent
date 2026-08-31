"""
Évaluation d'un CV contre la grille d'une offre.

Principe : l'IA REMPLIT la grille, elle ne la choisit pas. Ce module
reçoit les critères en paramètre, ne lit aucune configuration, et n'a
aucun accès en écriture à la grille. Sa réponse est ensuite filtrée
contre la liste des clés autorisées : un critère inventé est jeté, un
critère oublié devient un trou explicite (jamais un zéro).
"""
from __future__ import annotations

import json
import logging
from typing import Any

from config import settings
from services.gemini_client import GeminiClient
from services.scoring import ANCRAGES, NIVEAU_MAX, niveau_vers_note

logger = logging.getLogger(__name__)

# Toute modification du prompt doit incrémenter cette version : elle est
# enregistrée avec chaque note et permet d'expliquer un écart entre deux passages.
PROMPT_VERSION = "grille-v1"

_ECHELLE = "\n".join(f"  {n} = {libelle}" for n, libelle in ANCRAGES.items())


def _prompt(criteres: list[dict[str, Any]], avec_identite: bool) -> str:
    """Construit la consigne à partir de la grille — et de rien d'autre."""
    liste = "\n".join(
        f'  - "{c["cle"]}" ({c["libelle"]}) : {c["description"]}' for c in criteres
    )
    exemple_criteres = {
        c["cle"]: {"niveau": 3, "justification": "Ce que le CV prouve, en une phrase."}
        for c in criteres
    }

    bloc_identite = ""
    if avec_identite:
        bloc_identite = """  "nom_complet": "Prénom Nom",
  "email": "email@exemple.com",
  "telephone": "+212XXXXXXXXX",
  "resume": "Synthèse du profil en 2 phrases.",
"""

    return f"""Tu es un évaluateur de candidatures. Tu ne décides pas de ce qui compte :
les critères ci-dessous t'ont été imposés par le recruteur. Tu te contentes
de les remplir à partir des preuves présentes dans le CV.

CRITÈRES À ÉVALUER — exactement ceux-ci, ni plus ni moins :
{liste}

ÉCHELLE — la même pour tous les critères, tu ne l'adaptes jamais :
{_ECHELLE}

RÈGLES ABSOLUES :
- La fiche de poste fournie dans `job_description` est la référence pour juger.
- N'évalue QUE sur des preuves explicitement écrites dans le CV. Aucune supposition,
  aucune extrapolation à partir d'un intitulé de poste ou d'un nom d'école.
- Absence de preuve = niveau 0. Ne compense jamais un critère par un autre.
- N'ajoute aucun critère, n'en omets aucun, ne renomme aucune clé.
- Chaque justification cite ce que tu as réellement lu dans le CV, en une phrase.

Retourne UNIQUEMENT un JSON valide de cette forme exacte :
{{
{bloc_identite}  "criteres": {json.dumps(exemple_criteres, ensure_ascii=False, indent=4)}
}}"""


def _valider(
    brut: dict[str, Any], criteres: list[dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    """
    Filtre la réponse du modèle contre la grille.

    C'est ici que se joue la séparation des responsabilités : ce que l'IA
    renvoie hors de la grille n'existe pas, et ce qu'elle oublie reste un trou.
    """
    autorisees = {c["cle"] for c in criteres}
    recu = brut.get("criteres")
    if not isinstance(recu, dict):
        recu = {}

    inconnues = set(recu) - autorisees
    if inconnues:
        logger.warning("Critères inventés par le modèle, ignorés : %s", sorted(inconnues))

    resultat: dict[str, dict[str, Any]] = {}
    for cle in autorisees:
        item = recu.get(cle)
        if not isinstance(item, dict) or item.get("niveau") is None:
            continue  # trou assumé, surtout pas un zéro
        try:
            niveau = int(item["niveau"])
        except (TypeError, ValueError):
            continue
        niveau = max(0, min(NIVEAU_MAX, niveau))
        justification = str(item.get("justification") or "").strip()
        resultat[cle] = {
            "niveau": niveau,
            "note": niveau_vers_note(niveau),
            "justification": justification,
        }

    manquants = autorisees - set(resultat)
    if manquants:
        logger.warning("Critères non évalués par le modèle : %s", sorted(manquants))

    return resultat


async def evaluer(
    cv_texte: str,
    jd_texte: str,
    criteres: list[dict[str, Any]],
    client: GeminiClient,
    avec_identite: bool = True,
) -> dict[str, Any]:
    """
    Évalue un CV sur les critères fournis.

    Sert aussi bien à la première évaluation (tous les critères) qu'à une
    réévaluation partielle : passer uniquement les critères manquants ne
    redemande que ceux-là, pas une réanalyse complète du CV.
    """
    if not criteres:
        raise ValueError("Aucun critère à évaluer.")

    charge = {
        "job_description": jd_texte,
        "cv_text": cv_texte[:12000],
    }

    brut = await client.generate_json(
        system_instruction=_prompt(criteres, avec_identite),
        user_content=json.dumps(charge, ensure_ascii=False),
        max_tokens=2500,
    )

    return {
        "identite": {
            "nom": (brut.get("nom_complet") or brut.get("name") or "").strip() or None,
            "email": (brut.get("email") or "").strip() or None,
            "telephone": (brut.get("telephone") or "").strip() or None,
            "resume": (brut.get("resume") or "").strip(),
        }
        if avec_identite
        else {},
        "criteres": _valider(brut, criteres),
        "modele": settings.gemini_model,
        "prompt_version": PROMPT_VERSION,
    }
