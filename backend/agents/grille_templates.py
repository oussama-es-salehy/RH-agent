"""
Modèles de grille proposés au recruteur à la création d'une offre.

Ce ne sont QUE des points de départ pré-remplis dans le formulaire :
aucune logique d'exécution ne les lit. Une fois l'offre créée, sa grille
vit en base et n'a plus aucun lien avec ce fichier — modifier un modèle
ici n'affecte aucune offre existante.

C'est ici qu'ont atterri les deux offres autrefois codées en dur.
"""

MODELES: dict[str, dict] = {
    # Grille neutre, applicable à n'importe quel poste. Reprend les quatre
    # critères et les poids qui servaient autrefois de configuration par défaut
    # (agents/scoring_config.py, DEFAULT_CONFIG). Proposée en premier : elle est
    # le point de départ le moins engageant pour une offre d'un métier
    # quelconque, là où Finance ou Développement présupposent la filière.
    "generaliste": {
        "libelle": "Généraliste",
        "seuil": 70,
        "criteres": [
            {
                "cle": "competences",
                "libelle": "Compétences",
                "description": (
                    "Compétences techniques globales : outils, méthodes et savoir-faire "
                    "métier explicitement demandés par la fiche de poste."
                ),
                "poids": 40,
            },
            {
                "cle": "experience",
                "libelle": "Expérience",
                "description": (
                    "Expérience professionnelle pertinente : nombre d'années et "
                    "proximité des missions exercées avec celles du poste."
                ),
                "poids": 30,
            },
            {
                "cle": "formation",
                "libelle": "Formation",
                "description": (
                    "Formation académique : niveau de diplôme atteint et adéquation "
                    "de la spécialité avec le poste."
                ),
                "poids": 20,
            },
            {
                "cle": "soft_skills",
                "libelle": "Savoir-être",
                "description": (
                    "Compétences comportementales : autonomie, communication, "
                    "travail en équipe, telles qu'attestées par des situations décrites."
                ),
                "poids": 10,
            },
        ],
    },

    "finance": {
        "libelle": "Finance",
        "seuil": 70,
        "criteres": [
            {
                "cle": "experience_finance",
                "libelle": "Expérience finance",
                "description": (
                    "Années et qualité de l'expérience en finance d'entreprise, "
                    "audit ou contrôle de gestion."
                ),
                "poids": 30,
            },
            {
                "cle": "diplome",
                "libelle": "Diplôme",
                "description": (
                    "Niveau et spécialité du diplôme (finance, comptabilité, gestion, audit)."
                ),
                "poids": 25,
            },
            {
                "cle": "outils",
                "libelle": "Outils",
                "description": "Excel avancé, Power BI, SAP, outils de reporting.",
                "poids": 20,
            },
            {
                "cle": "langues",
                "libelle": "Langues",
                "description": "Français courant, anglais professionnel.",
                "poids": 15,
            },
            {
                "cle": "savoir_etre",
                "libelle": "Savoir-être",
                "description": "Rigueur, esprit analytique, autonomie, communication.",
                "poids": 10,
            },
        ],
    },
    "developpement": {
        "libelle": "Développement",
        "seuil": 70,
        "criteres": [
            {
                "cle": "stack_technique",
                "libelle": "Stack technique",
                "description": (
                    "Correspondance avec la stack demandée : React, Spring Boot "
                    "ou Node.js, Docker."
                ),
                "poids": 35,
            },
            {
                "cle": "projets",
                "libelle": "Projets",
                "description": (
                    "Projets livrés, dépôts publics, expérience professionnelle en développement."
                ),
                "poids": 25,
            },
            {
                "cle": "formation",
                "libelle": "Formation",
                "description": "Diplôme en informatique ou génie logiciel, niveau atteint.",
                "poids": 20,
            },
            {
                "cle": "methodes",
                "libelle": "Méthodes",
                "description": "Git, intégration continue, Agile/Scrum, conteneurisation.",
                "poids": 10,
            },
            {
                "cle": "savoir_etre",
                "libelle": "Savoir-être",
                "description": "Autonomie, communication, capacité à livrer, travail en équipe.",
                "poids": 10,
            },
        ],
    },
    "vierge": {
        "libelle": "Vierge",
        "seuil": 70,
        "criteres": [
            {
                "cle": "critere_1",
                "libelle": "Nouveau critère",
                "description": "Décrivez ce que l'IA doit chercher dans le CV.",
                "poids": 50,
            },
        ],
    },
}


def lister_modeles() -> list[dict]:
    """Modèles au format attendu par l'écran de configuration."""
    return [
        {
            "id": mid,
            "libelle": m["libelle"],
            "seuil": m["seuil"],
            "criteres": m["criteres"],
        }
        for mid, m in MODELES.items()
    ]
