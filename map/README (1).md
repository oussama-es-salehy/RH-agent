# Pipeline Scoring CVs — FEKRA Group

Scoring automatique de CVs via Claude API.  
Deux offres configurées : **Finance** et **Développement**.

---

## Installation

```bash
pip install -r requirements.txt
cp .env.example .env
# Éditer .env et y mettre ta clé ANTHROPIC_API_KEY
```

---

## Utilisation

### 1. Scorer un CV unique

```bash
python scorer.py scorer cvs/yasmine_alaoui.pdf Finance
python scorer.py scorer cvs/omar_dev.pdf Développement --nom "Omar Benjelloun"
```

**Sortie :**
```
==================================================
Candidat  : Yasmine Alaoui
Offre     : Finance
Score     : 88/100
Statut    : Qualifié
Résumé    : Excellente correspondance. Expérience solide en audit...
Fichier   : results/abc123_fin.json
==================================================
```

### 2. Scorer tous les CVs d'un dossier

```bash
# Tous les PDFs du dossier cvs/ pour l'offre Finance
python scorer.py dossier cvs/ Finance

# Avec un délai personnalisé entre les appels API
python scorer.py dossier cvs/ Développement --delai 3.0
```

### 3. Générer le rapport consolidé

```bash
# Toutes les offres
python scorer.py rapport

# Filtré par offre
python scorer.py rapport --offre Finance
```

---

## Serveur webhook (intégration site web / n8n)

Lance le serveur Flask qui reçoit les CVs automatiquement :

```bash
python webhook.py
# Écoute sur http://0.0.0.0:5050
```

**Endpoints disponibles :**

| Méthode | Route | Description |
|---------|-------|-------------|
| POST | `/upload-cv` | Recevoir et scorer un CV |
| GET | `/candidats` | Liste des candidats (avec filtres) |
| GET | `/candidat/<id>` | Détail complet d'un candidat |
| GET | `/rapport` | Rapport consolidé |
| GET | `/health` | Santé du serveur |

**Exemple d'appel depuis ton formulaire web :**

```javascript
const form = new FormData();
form.append("cv", fichierPDF);          // fichier PDF
form.append("offre", "Finance");         // ou "Développement"
form.append("nom", "Yasmine Alaoui");    // optionnel

const res = await fetch("http://ton-serveur:5050/upload-cv", {
  method: "POST",
  body: form
});
const data = await res.json();
console.log(data.score, data.statut);
```

**Filtres sur `/candidats` :**
```
GET /candidats?offre=Finance&statut=Qualifié&min=70
```

---

## Structure des fichiers JSON produits

```json
{
  "id": "abc123def456_fin",
  "candidat": "Yasmine Alaoui",
  "offre": "Finance",
  "date_scoring": "2026-06-29T14:32:11",
  "score_global": 88,
  "statut": "Qualifié",
  "scores_criteres": {
    "experience_financiere": 90,
    "diplome": 85,
    "outils": 80,
    "langues": 90,
    "soft_skills": 85
  },
  "points_forts": ["5 ans audit Deloitte", "Power BI + SAP", "Double diplôme"],
  "points_faibles": ["Pas de mention contrôle de gestion"],
  "justification": "Profil senior très aligné avec l'offre...",
  "competences_detectees": ["Excel", "Power BI", "SAP", "Audit", "IFRS"],
  "annees_experience": 5,
  "dernier_diplome": "Master Finance - HEM 2021",
  "langues_detectees": ["Français", "Anglais", "Arabe"]
}
```

---

## Modifier les pondérations

Dans `scorer.py`, section `OFFRES_CONFIG`, tu peux ajuster :
- **`description_poste`** : le texte de l'offre envoyé à Claude
- **`criteres`** + **`poids`** : les critères et leur poids (total = 100%)
- **`seuil_qualifie`** / **`seuil_rejete`** : les seuils de statut

Aucune autre modification de code nécessaire.

---

## Ajouter une nouvelle offre

Dans `scorer.py`, duplique un bloc dans `OFFRES_CONFIG` et adapte :

```python
"Marketing": {
    "description_poste": "...",
    "criteres": {
        "experience_marketing": {"poids": 30, "description": "..."},
        ...
    },
    "seuil_qualifie": 70,
    "seuil_rejete": 50
}
```

C'est tout. Le pipeline fonctionne automatiquement avec la nouvelle offre.
