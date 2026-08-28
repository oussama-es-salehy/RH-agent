"""
Analyse CV en une seule requête LLM (single-shot).
Le prompt inclut les critères pondérés spécifiques à l'offre pour obtenir
un scoring structuré par critère, un score global pondéré et une justification.
"""
import json
import logging
from typing import Any

from agents.scoring_config import (
    compute_score_from_criteres,
    determine_recommandation,
    determine_statut,
    determine_tag,
    get_offre_config,
)
from config import settings
from services.gemini_client import GeminiClient

logger = logging.getLogger(__name__)


def _build_single_shot_prompt(config: dict) -> str:
    """Construit le system prompt avec les critères pondérés de l'offre."""
    criteres_str = "\n".join(
        f"  - {nom} (poids {info['poids']}%) : {info['description']}"
        for nom, info in config["criteres"].items()
    )
    noms_criteres = list(config["criteres"].keys())
    exemple_scores = {k: 80 for k in noms_criteres}

    return f"""Tu es un expert RH senior spécialisé dans le recrutement.

Analyse le CV par rapport à la fiche de poste fournie.
Score chaque critère de 0 à 100 selon sa correspondance avec l'offre.

CRITÈRES D'ÉVALUATION (total = 100%) :
{criteres_str}

RÈGLES DE SCORING TRÈS STRICTES :
- LIS ATTENTIVEMENT le champ `job_description` fourni. C'est la source de vérité absolue.
- Les exigences spécifiques, mots-clés, et années d'expérience mentionnés dans le `job_description` priment sur les descriptions génériques des critères.
- Sois extrêmement sévère : base-toi UNIQUEMENT sur des preuves explicites écrites dans le CV.
- Pénalise fortement (score inférieur à 30) tout critère si le candidat ne possède pas les compétences ou l'expérience expressément demandées dans le `job_description`.
- Un score au-delà de 80 ne doit être donné qu'aux profils parfaitement alignés avec TOUTES les exigences de la fiche de poste.
- Détecte avec précision les compétences, langues, diplômes et années d'expérience réellement acquis.

Retourne UNIQUEMENT un JSON valide avec exactement cette structure :
{{
  "nom_complet": "Prénom Nom",
  "email": "email@exemple.com",
  "telephone": "+212XXXXXXXXX",
  "scores_criteres": {json.dumps(exemple_scores, ensure_ascii=False)},
  "points_forts": ["Point fort 1", "Point fort 2"],
  "points_faibles": ["Point faible 1"],
  "justification": "Résumé de l'analyse en 2-3 phrases.",
  "competences_detectees": ["compétence1", "compétence2"],
  "annees_experience": 3,
  "dernier_diplome": "Master Finance - HEM 2021",
  "langues_detectees": ["Français", "Anglais"]
}}"""


async def analyze_cv_single_shot(
    cv_text: str,
    jd_text: str,
    jd_data: dict[str, Any],
    client: GeminiClient,
    job_title: str | None = None,
) -> dict[str, Any]:
    """
    Analyse un CV en une requête LLM avec scoring par critères pondérés.

    Le score global est calculé localement en appliquant les pondérations
    définies dans OFFRES_CONFIG (ou la config par défaut si offre inconnue).
    """
    # Sélectionner la config selon le titre de l'offre
    config = get_offre_config(job_title)
    system_prompt = _build_single_shot_prompt(config)

    user_payload = {
        "job_description": jd_text,
        "job_title": job_title or "Non précisé",
        "cv_text": cv_text[:12000],
    }

    data = await client.generate_json(
        system_instruction=system_prompt,
        user_content=json.dumps(user_payload, ensure_ascii=False),
        max_tokens=2500,
    )

    # Complète les critères manquants à zéro pour garantir un affichage complet
    raw_scores = data.get("scores_criteres", {})
    scores_criteres = {
        nom: int(raw_scores.get(nom, 0))
        for nom in config["criteres"].keys()
    }
    score_global = compute_score_from_criteres(scores_criteres, config)

    # Déterminer statut, tag et recommandation cohérents
    statut = determine_statut(score_global, config)
    tag = determine_tag(score_global)
    recommandation = determine_recommandation(statut)

    nom = data.get("nom_complet") or data.get("name") or "Candidat"

    return {
        # Identité
        "name": nom,
        "nom_complet": nom,
        "email": data.get("email"),
        "telephone": data.get("telephone"),
        # Scoring structuré
        "score_global": score_global,
        "scores_criteres": scores_criteres,
        "scores_domaines": scores_criteres,   # compat legacy frontend
        "statut": statut,
        "tag": tag,
        "recommandation": recommandation,
        # Détails qualitatifs
        "points_forts": data.get("points_forts", []),
        "points_faibles": data.get("points_faibles", []),
        "justification": data.get("justification", ""),
        "summary": data.get("justification", ""),   # compat legacy
        # Enrichissement CV
        "competences_detectees": data.get("competences_detectees", []),
        "annees_experience": data.get("annees_experience"),
        "dernier_diplome": data.get("dernier_diplome", ""),
        "langues_detectees": data.get("langues_detectees", []),
        # Méta
        "ponderations_appliquees": {
            k: v["poids"] for k, v in config["criteres"].items()
        },
        "seuil_qualifie": config.get("seuil_qualifie", 70),
        "seuil_rejete": config.get("seuil_rejete", 50),
        "jd_analysis": jd_data,
        "fallback_mode": False,
    }
