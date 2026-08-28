"""
Pipeline de scoring automatique de CVs — FEKRA Group
Supporte deux offres : Finance et Développement
Extraction PDF → Claude API → stockage JSON
"""

import os
import json
import time
import logging
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional

import anthropic
import pymupdf  # PyMuPDF : extraction PDF

# ─────────────────────────────────────────────
# CONFIGURATION PONDÉRATIONS PAR OFFRE
# Modifie ces valeurs sans toucher au code métier
# ─────────────────────────────────────────────
OFFRES_CONFIG = {
    "Finance": {
        "description_poste": """
Nous recherchons un(e) Analyste Financier(e) pour rejoindre FEKRA Group.

Missions principales :
- Analyse et contrôle des états financiers
- Élaboration des reportings mensuels (P&L, bilan, trésorerie)
- Modélisation financière et forecasting sous Excel / Power BI
- Suivi budgétaire et analyse des écarts
- Participation aux clôtures comptables

Profil recherché :
- Bac+5 en Finance, Comptabilité, Audit ou Gestion (HEM, ENCG, ISCAE, ou équivalent)
- 2 à 5 ans d'expérience en finance d'entreprise, audit ou contrôle de gestion
- Maîtrise d'Excel avancé (TCD, formules complexes), Power BI, SAP appréciés
- Rigueur, esprit analytique, autonomie
- Français courant, Anglais professionnel requis
        """,
        "criteres": {
            "experience_financiere": {
                "poids": 30,
                "description": "Années et qualité de l'expérience en finance, audit, contrôle de gestion"
            },
            "diplome": {
                "poids": 25,
                "description": "Niveau et spécialité du diplôme (Finance, Comptabilité, Gestion)"
            },
            "outils": {
                "poids": 20,
                "description": "Maîtrise Excel avancé, Power BI, SAP, outils de reporting"
            },
            "langues": {
                "poids": 15,
                "description": "Niveau en Français et Anglais, autres langues"
            },
            "soft_skills": {
                "poids": 10,
                "description": "Rigueur, esprit analytique, communication, travail en équipe"
            }
        },
        "seuil_qualifie": 70,
        "seuil_rejete": 50
    },

    "Développement": {
        "description_poste": """
Nous recherchons un(e) Développeur(se) Full-Stack pour rejoindre FEKRA Group.

Missions principales :
- Développement d'applications web et mobiles (React, Vue, Angular en front / Spring Boot, Node.js en back)
- Participation à la conception de l'architecture technique
- Intégration d'APIs tierces et services cloud
- Écriture de tests unitaires et participation aux revues de code
- Déploiement CI/CD sur environnement cloud (AWS, Azure, OVHcloud)

Profil recherché :
- Bac+5 en Informatique ou Génie Logiciel (ENSIAS, INPT, FST, ou équivalent)
- 2 à 4 ans d'expérience en développement Full-Stack
- Maîtrise d'au moins un framework front (React préféré) et un back (Spring Boot ou Node.js)
- Connaissance de Git, Docker, principes Agile/Scrum
- Capacité à livrer des projets autonomement
        """,
        "criteres": {
            "stack_technique": {
                "poids": 35,
                "description": "Correspondance avec la stack demandée (React, Spring Boot, Node.js, Docker)"
            },
            "projets_experience": {
                "poids": 25,
                "description": "Projets réalisés, GitHub, expérience pro en développement"
            },
            "formation": {
                "poids": 20,
                "description": "Diplôme en informatique ou génie logiciel, niveau"
            },
            "methodes": {
                "poids": 10,
                "description": "Connaissance Git, CI/CD, Agile/Scrum, Docker"
            },
            "soft_skills": {
                "poids": 10,
                "description": "Autonomie, communication, capacité à livrer, travail en équipe"
            }
        },
        "seuil_qualifie": 70,
        "seuil_rejete": 50
    }
}

# ─────────────────────────────────────────────
# LOGGING
# ─────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("logs/scoring.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# EXTRACTION PDF
# ─────────────────────────────────────────────
def extraire_texte_pdf(chemin_pdf: str) -> str:
    """Extrait le texte d'un PDF avec PyMuPDF."""
    chemin = Path(chemin_pdf)
    if not chemin.exists():
        raise FileNotFoundError(f"Fichier introuvable : {chemin_pdf}")
    if chemin.suffix.lower() != ".pdf":
        raise ValueError(f"Format non supporté : {chemin.suffix} (PDF requis)")

    doc = pymupdf.open(str(chemin))
    pages_texte = []
    for num_page in range(len(doc)):
        page = doc[num_page]
        texte = page.get_text("text")
        if texte.strip():
            pages_texte.append(f"[PAGE {num_page + 1}]\n{texte}")
    doc.close()

    texte_complet = "\n\n".join(pages_texte)
    if not texte_complet.strip():
        raise ValueError("Aucun texte extractible — PDF peut-être scanné sans OCR")

    log.info(f"PDF extrait : {chemin.name} ({len(doc)} page(s), {len(texte_complet)} caractères)")
    return texte_complet


# ─────────────────────────────────────────────
# CONSTRUCTION DU PROMPT DE SCORING
# ─────────────────────────────────────────────
def construire_prompt(texte_cv: str, nom_offre: str, config: dict) -> str:
    """Construit le prompt envoyé à Claude pour scorer le CV."""

    criteres_str = "\n".join([
        f"- {nom} (poids {info['poids']}%) : {info['description']}"
        for nom, info in config["criteres"].items()
    ])

    noms_criteres = list(config["criteres"].keys())
    exemple_json = {
        "score_global": 75,
        "scores_criteres": {k: 80 for k in noms_criteres},
        "statut": "Qualifié",
        "points_forts": ["Point fort 1", "Point fort 2"],
        "points_faibles": ["Point faible 1"],
        "justification": "Résumé de l'analyse en 2-3 phrases.",
        "competences_detectees": ["compétence1", "compétence2"],
        "annees_experience": 3,
        "dernier_diplome": "Master Finance - HEM 2021",
        "langues_detectees": ["Français", "Anglais"]
    }

    return f"""Tu es un expert RH senior spécialisé dans le recrutement pour des entreprises technologiques.

OFFRE D'EMPLOI : {nom_offre}
{config['description_poste']}

CRITÈRES D'ÉVALUATION (total = 100%) :
{criteres_str}

CV DU CANDIDAT :
{texte_cv[:6000]}

INSTRUCTIONS :
1. Analyse ce CV par rapport à l'offre ci-dessus.
2. Score chaque critère de 0 à 100 selon sa correspondance avec l'offre.
3. Calcule le score_global en appliquant les pondérations (somme pondérée).
4. Détermine le statut : "Qualifié" si score >= {config['seuil_qualifie']}, "À revoir" si >= {config['seuil_rejete']}, sinon "Rejeté".
5. Sois objectif et factuel — base-toi uniquement sur ce qui est écrit dans le CV.

Réponds UNIQUEMENT avec un JSON valide, sans texte avant ni après, sans backticks :
{json.dumps(exemple_json, ensure_ascii=False, indent=2)}"""


# ─────────────────────────────────────────────
# APPEL CLAUDE API
# ─────────────────────────────────────────────
def scorer_cv_via_claude(
    texte_cv: str,
    nom_offre: str,
    config: dict,
    client: anthropic.Anthropic,
    retries: int = 3
) -> dict:
    """Envoie le CV à Claude et récupère le scoring JSON."""

    prompt = construire_prompt(texte_cv, nom_offre, config)

    for tentative in range(1, retries + 1):
        try:
            log.info(f"Appel Claude API (tentative {tentative}/{retries})...")
            reponse = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )

            texte_reponse = reponse.content[0].text.strip()

            # Nettoyage au cas où Claude ajouterait des backticks malgré la consigne
            if texte_reponse.startswith("```"):
                texte_reponse = texte_reponse.split("```")[1]
                if texte_reponse.startswith("json"):
                    texte_reponse = texte_reponse[4:]

            resultat = json.loads(texte_reponse)

            # Validation des champs obligatoires
            champs_requis = ["score_global", "scores_criteres", "statut", "justification"]
            for champ in champs_requis:
                if champ not in resultat:
                    raise ValueError(f"Champ manquant dans la réponse : {champ}")

            # Validation score_global
            score = int(resultat["score_global"])
            if not 0 <= score <= 100:
                raise ValueError(f"Score hors plage : {score}")
            resultat["score_global"] = score

            log.info(f"Score obtenu : {score}/100 — {resultat['statut']}")
            return resultat

        except json.JSONDecodeError as e:
            log.warning(f"Réponse non JSON (tentative {tentative}) : {e}")
        except anthropic.RateLimitError:
            log.warning(f"Rate limit atteint, pause 30s...")
            time.sleep(30)
        except Exception as e:
            log.warning(f"Erreur tentative {tentative} : {e}")

        if tentative < retries:
            time.sleep(5 * tentative)

    raise RuntimeError(f"Scoring échoué après {retries} tentatives")


# ─────────────────────────────────────────────
# PIPELINE PRINCIPAL
# ─────────────────────────────────────────────
def scorer_cv(
    chemin_pdf: str,
    nom_offre: str,
    nom_candidat: Optional[str] = None,
    api_key: Optional[str] = None
) -> dict:
    """
    Pipeline complet : PDF → extraction → Claude API → JSON résultat.

    Args:
        chemin_pdf:   Chemin vers le fichier PDF du CV
        nom_offre:    "Finance" ou "Développement"
        nom_candidat: Nom optionnel (extrait du nom de fichier si absent)
        api_key:      Clé Anthropic (utilise ANTHROPIC_API_KEY si absent)

    Returns:
        Dictionnaire complet du résultat de scoring
    """
    # Validation de l'offre
    if nom_offre not in OFFRES_CONFIG:
        offres_dispo = list(OFFRES_CONFIG.keys())
        raise ValueError(f"Offre inconnue : '{nom_offre}'. Disponibles : {offres_dispo}")

    config = OFFRES_CONFIG[nom_offre]

    # Nom du candidat par défaut = nom du fichier sans extension
    chemin = Path(chemin_pdf)
    if not nom_candidat:
        nom_candidat = chemin.stem.replace("_", " ").replace("-", " ").title()

    log.info(f"Scoring de '{nom_candidat}' pour l'offre '{nom_offre}'...")

    # Extraction PDF
    texte_cv = extraire_texte_pdf(chemin_pdf)

    # Empreinte unique du CV (évite de re-scorer si déjà traité)
    hash_cv = hashlib.md5(texte_cv.encode()).hexdigest()[:12]

    # Client Anthropic
    cle = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not cle:
        raise EnvironmentError(
            "Clé API manquante. Définir la variable ANTHROPIC_API_KEY "
            "ou passer api_key en paramètre."
        )
    client = anthropic.Anthropic(api_key=cle)

    # Scoring via Claude
    scoring = scorer_cv_via_claude(texte_cv, nom_offre, config, client)

    # Construction du résultat final
    maintenant = datetime.now().isoformat()
    resultat = {
        "id": f"{hash_cv}_{nom_offre[:3].lower()}",
        "candidat": nom_candidat,
        "offre": nom_offre,
        "fichier_source": chemin.name,
        "date_scoring": maintenant,
        "score_global": scoring["score_global"],
        "statut": scoring["statut"],
        "scores_criteres": scoring.get("scores_criteres", {}),
        "points_forts": scoring.get("points_forts", []),
        "points_faibles": scoring.get("points_faibles", []),
        "justification": scoring.get("justification", ""),
        "competences_detectees": scoring.get("competences_detectees", []),
        "annees_experience": scoring.get("annees_experience"),
        "dernier_diplome": scoring.get("dernier_diplome", ""),
        "langues_detectees": scoring.get("langues_detectees", []),
        "pondérations_appliquées": {
            k: v["poids"] for k, v in config["criteres"].items()
        }
    }

    # Sauvegarde JSON individuelle
    fichier_sortie = Path("results") / f"{resultat['id']}.json"
    fichier_sortie.parent.mkdir(parents=True, exist_ok=True)
    with open(fichier_sortie, "w", encoding="utf-8") as f:
        json.dump(resultat, f, ensure_ascii=False, indent=2)

    log.info(f"Résultat sauvegardé : {fichier_sortie}")
    return resultat


# ─────────────────────────────────────────────
# TRAITEMENT EN MASSE D'UN DOSSIER
# ─────────────────────────────────────────────
def scorer_dossier(
    dossier_cvs: str,
    nom_offre: str,
    delai_entre_appels: float = 2.0
) -> list[dict]:
    """
    Score tous les PDFs d'un dossier pour une offre donnée.
    Ignore les CVs déjà scorés (basé sur l'ID hash).

    Args:
        dossier_cvs:          Chemin du dossier contenant les PDFs
        nom_offre:            "Finance" ou "Développement"
        delai_entre_appels:   Pause en secondes entre chaque appel API

    Returns:
        Liste des résultats de scoring
    """
    dossier = Path(dossier_cvs)
    pdfs = sorted(dossier.glob("*.pdf"))

    if not pdfs:
        log.warning(f"Aucun PDF trouvé dans : {dossier}")
        return []

    log.info(f"{len(pdfs)} CV(s) trouvé(s) dans '{dossier}' pour l'offre '{nom_offre}'")

    # Charger les IDs déjà traités pour éviter les doublons
    ids_existants = {
        f.stem for f in Path("results").glob("*.json")
    }

    resultats = []
    erreurs = []

    for i, pdf in enumerate(pdfs, 1):
        log.info(f"[{i}/{len(pdfs)}] Traitement : {pdf.name}")

        try:
            resultat = scorer_cv(str(pdf), nom_offre)

            if resultat["id"] in ids_existants:
                log.info(f"Déjà scoré, ignoré : {pdf.name}")
                continue

            resultats.append(resultat)
            ids_existants.add(resultat["id"])

            if i < len(pdfs):
                time.sleep(delai_entre_appels)

        except Exception as e:
            log.error(f"Erreur sur {pdf.name} : {e}")
            erreurs.append({"fichier": pdf.name, "erreur": str(e)})

    # Rapport de traitement
    log.info(
        f"Terminé : {len(resultats)} scorés, "
        f"{len(erreurs)} erreur(s), "
        f"{len(pdfs) - len(resultats) - len(erreurs)} ignorés (doublons)"
    )

    if erreurs:
        chemin_erreurs = Path("logs") / f"erreurs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(chemin_erreurs, "w", encoding="utf-8") as f:
            json.dump(erreurs, f, ensure_ascii=False, indent=2)
        log.warning(f"Erreurs enregistrées dans : {chemin_erreurs}")

    return resultats


# ─────────────────────────────────────────────
# GÉNÉRATION DU RAPPORT CONSOLIDÉ
# ─────────────────────────────────────────────
def generer_rapport(
    dossier_resultats: str = "results",
    offre_filtre: Optional[str] = None
) -> dict:
    """
    Lit tous les JSONs de résultats et génère un rapport consolidé.

    Returns:
        Dictionnaire avec stats globales + liste triée des candidats
    """
    dossier = Path(dossier_resultats)
    fichiers = list(dossier.glob("*.json"))

    if not fichiers:
        return {"total": 0, "candidats": [], "stats": {}}

    candidats = []
    for f in fichiers:
        with open(f, encoding="utf-8") as fp:
            data = json.load(fp)
        if offre_filtre and data.get("offre") != offre_filtre:
            continue
        candidats.append(data)

    # Tri par score décroissant
    candidats.sort(key=lambda x: x["score_global"], reverse=True)

    # Stats par offre
    stats_par_offre = {}
    for c in candidats:
        offre = c["offre"]
        if offre not in stats_par_offre:
            stats_par_offre[offre] = {
                "total": 0, "qualifies": 0, "a_revoir": 0,
                "rejetes": 0, "score_moyen": 0, "scores": []
            }
        s = stats_par_offre[offre]
        s["total"] += 1
        s["scores"].append(c["score_global"])
        if c["statut"] == "Qualifié":
            s["qualifies"] += 1
        elif c["statut"] == "À revoir":
            s["a_revoir"] += 1
        else:
            s["rejetes"] += 1

    for offre, s in stats_par_offre.items():
        s["score_moyen"] = round(sum(s["scores"]) / len(s["scores"]), 1) if s["scores"] else 0
        del s["scores"]

    rapport = {
        "genere_le": datetime.now().isoformat(),
        "total": len(candidats),
        "stats_par_offre": stats_par_offre,
        "candidats": candidats
    }

    # Sauvegarde du rapport
    chemin_rapport = Path("results") / f"rapport_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(chemin_rapport, "w", encoding="utf-8") as f:
        json.dump(rapport, f, ensure_ascii=False, indent=2)

    log.info(f"Rapport consolidé : {chemin_rapport} ({len(candidats)} candidats)")
    return rapport


# ─────────────────────────────────────────────
# POINT D'ENTRÉE CLI
# ─────────────────────────────────────────────
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Pipeline de scoring automatique de CVs — FEKRA Group"
    )
    subparsers = parser.add_subparsers(dest="commande")

    # Sous-commande : scorer un CV unique
    p_unique = subparsers.add_parser("scorer", help="Scorer un CV unique")
    p_unique.add_argument("pdf", help="Chemin vers le PDF du CV")
    p_unique.add_argument(
        "offre", choices=list(OFFRES_CONFIG.keys()),
        help="Offre d'emploi cible"
    )
    p_unique.add_argument("--nom", help="Nom du candidat (optionnel)")

    # Sous-commande : scorer un dossier entier
    p_dossier = subparsers.add_parser("dossier", help="Scorer tous les CVs d'un dossier")
    p_dossier.add_argument("chemin", help="Chemin du dossier contenant les PDFs")
    p_dossier.add_argument(
        "offre", choices=list(OFFRES_CONFIG.keys()),
        help="Offre d'emploi cible"
    )
    p_dossier.add_argument(
        "--delai", type=float, default=2.0,
        help="Pause en secondes entre les appels API (défaut : 2.0)"
    )

    # Sous-commande : générer le rapport
    p_rapport = subparsers.add_parser("rapport", help="Générer le rapport consolidé")
    p_rapport.add_argument(
        "--offre", choices=list(OFFRES_CONFIG.keys()),
        help="Filtrer par offre (optionnel)"
    )

    args = parser.parse_args()

    if args.commande == "scorer":
        res = scorer_cv(args.pdf, args.offre, nom_candidat=args.nom)
        print(f"\n{'='*50}")
        print(f"Candidat  : {res['candidat']}")
        print(f"Offre     : {res['offre']}")
        print(f"Score     : {res['score_global']}/100")
        print(f"Statut    : {res['statut']}")
        print(f"Résumé    : {res['justification']}")
        print(f"Fichier   : results/{res['id']}.json")
        print(f"{'='*50}\n")

    elif args.commande == "dossier":
        resultats = scorer_dossier(args.chemin, args.offre, args.delai)
        print(f"\n{len(resultats)} CV(s) scoré(s). Voir results/ pour les détails.\n")

    elif args.commande == "rapport":
        rapport = generer_rapport(offre_filtre=getattr(args, "offre", None))
        print(f"\n{'='*50}")
        print(f"Rapport : {rapport['total']} candidat(s) total")
        for offre, stats in rapport.get("stats_par_offre", {}).items():
            print(f"\n  {offre} :")
            print(f"    Total    : {stats['total']}")
            print(f"    Qualifiés: {stats['qualifies']}")
            print(f"    À revoir : {stats['a_revoir']}")
            print(f"    Rejetés  : {stats['rejetes']}")
            print(f"    Moy score: {stats['score_moyen']}/100")
        print(f"{'='*50}\n")

    else:
        parser.print_help()
