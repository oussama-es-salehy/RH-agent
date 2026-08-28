"""
Configuration des offres et critères de scoring pondérés.
Inspiré de map/scorer.py — chaque offre définit ses propres critères,
pondérations et seuils de qualification.

Pour ajouter une offre : dupliquer un bloc dans OFFRES_CONFIG.
"""

# ─────────────────────────────────────────────────────────────────────────────
# CONFIG PAR OFFRE
# Modifie uniquement cette section pour adapter les critères et poids
# Total des poids DOIT être 100 par offre
# ─────────────────────────────────────────────────────────────────────────────
OFFRES_CONFIG: dict = {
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
                "description": (
                    "Années et qualité de l'expérience en finance, audit, contrôle de gestion"
                ),
            },
            "diplome": {
                "poids": 25,
                "description": "Niveau et spécialité du diplôme (Finance, Comptabilité, Gestion)",
            },
            "outils": {
                "poids": 20,
                "description": "Maîtrise Excel avancé, Power BI, SAP, outils de reporting",
            },
            "langues": {
                "poids": 15,
                "description": "Niveau en Français et Anglais, autres langues",
            },
            "soft_skills": {
                "poids": 10,
                "description": "Rigueur, esprit analytique, communication, travail en équipe",
            },
        },
        "seuil_qualifie": 70,
        "seuil_rejete": 50,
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
        "keywords": ["développement", "developpement", "développeur", "developpeur",
                     "full-stack", "fullstack", "frontend", "backend",
                     "react", "node", "python", "django", "fastapi",
                     "software", "logiciel", "web", "mobile", "devops"],
        "criteres": {
            "stack_technique": {
                "poids": 35,
                "description": (
                    "Correspondance avec la stack demandée (React, Spring Boot, Node.js, Docker)"
                ),
            },
            "projets_experience": {
                "poids": 25,
                "description": "Projets réalisés, GitHub, expérience pro en développement",
            },
            "formation": {
                "poids": 20,
                "description": "Diplôme en informatique ou génie logiciel, niveau",
            },
            "methodes": {
                "poids": 10,
                "description": "Connaissance Git, CI/CD, Agile/Scrum, Docker",
            },
            "soft_skills": {
                "poids": 10,
                "description": "Autonomie, communication, capacité à livrer, travail en équipe",
            },
        },
        "seuil_qualifie": 70,
        "seuil_rejete": 50,
    },
}

# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

# Mots-clés par défaut pour chaque offre (utilisés si la config ne définit pas de "keywords")
_DEFAULT_KEYWORDS: dict[str, list[str]] = {
    "Finance": ["finance", "financier", "comptabilit", "audit", "contrôle",
                "tresor", "trésor", "budget", "bilan", "reporting"],
    "Développement": ["développement", "developpement", "développeur", "developpeur",
                      "full-stack", "fullstack", "frontend", "backend",
                      "react", "node", "python", "django", "fastapi",
                      "software", "logiciel", "web", "mobile", "devops",
                      "informatique", "ingénieur"],
}

DEFAULT_CONFIG = {
    "criteres": {
        "competences": {"poids": 40, "description": "Compétences techniques globales"},
        "experience": {"poids": 30, "description": "Expérience professionnelle pertinente"},
        "formation": {"poids": 20, "description": "Formation académique"},
        "soft_skills": {"poids": 10, "description": "Compétences comportementales"},
    },
    "seuil_qualifie": 70,
    "seuil_rejete": 50,
}


def get_offre_config(job_title: str | None) -> dict:
    """
    Retourne la configuration de l'offre correspondant au titre de poste.
    Recherche d'abord par correspondance de nom exact, puis par mots-clés.
    Retourne la config générique si aucune offre n'est trouvée.
    """
    if not job_title:
        return DEFAULT_CONFIG

    title_lower = job_title.lower()

    # 1. Correspondance directe du nom d'offre (ex: "Finance" dans le titre)
    for offre_name, config in OFFRES_CONFIG.items():
        if offre_name.lower() in title_lower:
            return config

    # 2. Correspondance par mots-clés (ex: "react" → Développement)
    for offre_name, config in OFFRES_CONFIG.items():
        keywords = config.get("keywords") or _DEFAULT_KEYWORDS.get(offre_name, [])
        if any(kw in title_lower for kw in keywords):
            return config

    return DEFAULT_CONFIG


def compute_score_from_criteres(scores_criteres: dict, config: dict) -> int:
    """
    Calcule le score global pondéré à partir des scores par critère.
    score_global = Σ (score_critere × poids_critere / 100)
    """
    criteres = config.get("criteres", {})
    total_poids = sum(c["poids"] for c in criteres.values())
    if total_poids == 0:
        return 0

    score_pondere = 0.0
    for nom_critere, info in criteres.items():
        score_critere = scores_criteres.get(nom_critere, 0)
        score_pondere += score_critere * (info["poids"] / total_poids)

    return min(100, max(0, round(score_pondere)))


def determine_statut(score: int, config: dict) -> str:
    """Détermine le statut RH selon les seuils de l'offre."""
    seuil_qualifie = config.get("seuil_qualifie", 70)
    seuil_rejete = config.get("seuil_rejete", 50)

    if score >= seuil_qualifie:
        return "Qualifié"
    if score >= seuil_rejete:
        return "À revoir"
    return "Rejeté"


def determine_tag(score: int) -> str:
    """Tag qualitatif basé sur le score global."""
    if score >= 85:
        return "Excellent"
    if score >= 75:
        return "Très bon"
    if score >= 60:
        return "Bon"
    if score >= 45:
        return "Moyen"
    return "Insuffisant"


def determine_recommandation(statut: str) -> str:
    """Recommandation RH basée sur le statut."""
    if statut == "Qualifié":
        return "Entretien"
    if statut == "À revoir":
        return "À considérer"
    return "Rejeter"
