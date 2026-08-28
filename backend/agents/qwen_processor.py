"""
Prompts système.

Seule l'analyse de fiche de poste subsiste : le scoring des CV est piloté par
les critères pondérés de agents/scoring_config.py, dont le prompt est construit
dynamiquement dans agents/single_shot.py.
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
