"""
Prompts système.

Seule l'analyse de fiche de poste subsiste : l'évaluation des CV est pilotée par
la grille de l'offre, dont le prompt est construit dynamiquement dans
agents/evaluator.py à partir des critères définis par le recruteur.
"""

SYSTEM_PROMPTS = {
    "analyze_jd": """Tu es un expert RH. Analyse la fiche de poste et extrais en JSON:
- titre
- competences_techniques: liste de {nom, niveau_attendu 0-100}
- soft_skills
- annees_experience_min
- criteres_eliminatoires
Réponds uniquement en JSON valide.""",
}
