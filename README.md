# 🤖 Agentic CV Analyzer — README

> Système d'analyse intelligente de CVs avec pipeline agentique IA, scoring automatisé et dashboard interactif.

---

## 📌 Vue d'ensemble

L'**Agentic CV Analyzer** est une application full-stack qui automatise le recrutement en analysant des CVs (PDF/DOCX) par rapport à une fiche de poste, calcule un score de compatibilité multi-critères pour chaque candidat, et présente les résultats dans un dashboard détaillé avec radar de compétences, classement et filtres.

L'architecture repose sur un **pipeline agentique** : chaque CV passe par une chaîne d'étapes spécialisées (extraction → analyse de la fiche de poste → scoring pondéré) orchestrées via l'API Gemini. Le modèle note chaque critère ; la pondération et les seuils sont calculés en Python (`agents/scoring_config.py`).

---

## 🏗️ Architecture générale

```
┌──────────────┐    ┌──────────────┐
│  CVs PDF/    │    │ Job          │
│  DOCX (lot)  │    │ Description  │
└──────┬───────┘    └──────┬───────┘
       │                   │
       ▼                   ▼
┌─────────────────────────────────┐
│         Agent Extracteur        │  ← PyMuPDF / python-docx
│  Parsing texte brut + métadonnées│
└────────────────┬────────────────┘
                 │
       ┌─────────┴──────────┐
       ▼                    ▼
┌─────────────┐    ┌────────────────┐
│ Agent       │    │ Agent Analyse  │
│ Parseur     │    │ Job Description│  ← Gemini API
│ de CV       │    │ (extraction    │
│ (structuré) │    │  compétences   │
└──────┬──────┘    │  requises)     │
       │           └───────┬────────┘
       └─────────┬─────────┘
                 ▼
┌────────────────────────────────────┐
│         Agent Scoring              │  ← Gemini API
│  Score global + scores par domaine │
│  (React, Node, Python, SQL, DevOps)│
└────────────────┬───────────────────┘
                 │
       ┌─────────┴──────────┐
       ▼                    ▼
┌─────────────┐    ┌────────────────┐
│ Agent       │    │ Agent Résumé   │
│ Classement  │    │ (synthèse      │
│ & Filtrage  │    │  candidat)     │
└──────┬──────┘    └───────┬────────┘
       └─────────┬─────────┘
                 ▼
┌────────────────────────────────────┐
│     Agrégateur de Résultats        │
│     (JSON structuré → Supabase)    │
└────────────────┬───────────────────┘
                 ▼
┌────────────────────────────────────┐
│      Dashboard React (Frontend)    │
│  Classement · Radar · Filtres      │
│  Export CSV · Détail candidat      │
└────────────────────────────────────┘
```

---

## 🛠️ Stack Technique

| Couche | Technologie | Rôle |
|--------|-------------|------|
| **Backend** | FastAPI (Python 3.11+) | API REST, orchestration des agents |
| **IA / LLM** | Gemini (`gemini-2.5-flash`) | Analyse de la fiche de poste et scoring des CVs |
| **Parsing PDF** | PyMuPDF (`fitz`) + Image OCR | Extraction texte des CVs PDF (convertir en images) |
| **Parsing DOCX** | `python-docx` + Image OCR | Extraction texte des CVs Word (convertir en images) |
| **Extraction Données (Images)** | Google Gemma 4 31B (OpenRouter) | Extraction de données à partir d'images [https://openrouter.ai/google/gemma-4-31b-it:free](https://openrouter.ai/google/gemma-4-31b-it:free) |
| **Base de données** | Supabase (PostgreSQL) | Stockage candidats, scores, résultats |
| **Frontend** | React + Tailwind CSS | Dashboard interactif |
| **Charts** | SVG natif / Recharts | Radar compétences, barres de score |
| **Auth** | ⚠️ Aucune — à implémenter (constat F-06) | Toutes les routes sont ouvertes |
| **Calcul du score** | Python déterministe | Pondérations et seuils par offre (`agents/scoring_config.py`) |
| **Déploiement** | Docker + Render / Railway | Containerisation et hébergement |

---

## 📂 Structure du Projet

```
cv-analyzer/
├── backend/
│   ├── main.py                  # Point d'entrée FastAPI
│   ├── agents/
│   │   ├── extractor.py         # Agent extraction PDF/DOCX
│   │   ├── jd_analyzer.py       # Agent analyse Job Description
│   │   ├── scoring_config.py    # Critères pondérés et seuils par offre
│   │   ├── single_shot.py       # Scoring d'un CV en une requête LLM
│   │   └── aggregator.py        # Orchestration du lot
│   ├── models/
│   │   └── job.py               # Modèle Pydantic de création d'offre
│   ├── services/
│   │   ├── gemini_client.py     # Client Gemini (scoring)
│   │   ├── json_utils.py        # Extraction JSON robuste des réponses LLM
│   │   ├── file_parser.py       # Parsing PDF + DOCX
│   │   └── supabase_client.py   # Client base de données
│   ├── api/
│   │   ├── routes_upload.py     # POST /upload/cvs
│   │   ├── routes_analyze.py    # POST /analyze
│   │   └── routes_results.py    # GET /results/{job_id}
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Dashboard.jsx     # Vue principale
│   │   │   ├── CandidateList.jsx # Classement candidats
│   │   │   ├── RadarChart.jsx    # Radar compétences SVG
│   │   │   ├── SkillBars.jsx     # Barres de scores
│   │   │   ├── FilterBar.jsx     # Filtres (top/mid/low)
│   │   │   └── MetricsRow.jsx    # KPIs en-tête
│   │   ├── hooks/
│   │   │   └── useAnalysis.js    # Hook fetch résultats
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── Dockerfile
│
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## ⚙️ Installation & Démarrage

### Prérequis

- Python 3.11+
- Node.js 18+
- Docker & Docker Compose (optionnel)
- Compte Google AI Studio (clé API Gemini)
- Compte Supabase (gratuit suffisant pour commencer)

### 1. Cloner le dépôt

```bash
git clone https://github.com/votre-org/cv-analyzer.git
cd cv-analyzer
```

### 2. Variables d'environnement

Copier `.env.example` en `.env` et remplir :

```env
# OpenRouter API (Gemma 4 31B — extraction par image uniquement, désactivée par défaut)
OPENROUTER_API_KEY=sk-or-...

# Gemma 4 31B - Extraction de données depuis images
GEMMA_MODEL=google/gemma-4-31b-it:free
GEMMA_API_ENDPOINT=https://openrouter.ai/api/v1/chat/completions


# Supabase
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_KEY=eyJ...

# App
MAX_CVS_PER_BATCH=50
DOCUMENT_TO_IMAGE_DPI=300  # Qualité de conversion PDF/DOCX -> images
ENABLE_IMAGE_EXTRACTION=true
```

**Important**: 
- 🖼️ **Google Gemma 4 31B** : Utilisé exclusivement pour extraire des données à partir d'images (PDF/WORD convertis)
- ⚙️ **Gemini 2.5 Flash** : analyse de la fiche de poste et notation des CVs par critère

### 3. Backend (FastAPI)

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 4. Frontend (React)

```bash
cd frontend
npm install
npm run dev
```

### 5. Avec Docker Compose

```bash
docker-compose up --build
```

L'app sera disponible sur `http://localhost:3000`.

---

## 📋 Pipeline d'Extraction de Données — Flux Détaillé

### Architecture d'Extraction

```
PDF/WORD Document
       │
       ▼
Convert to Images (PNG/JPG)
       │
       ▼
Google Gemma 4 31B (OpenRouter)
Extraction de données depuis images
       │
       ▼
Structured JSON Data
       │
       ▼
Gemini 2.5 Flash
Notation par critère
       │
       ▼
Results & Storage
```

### 1️⃣ Extraction depuis Images (Gemma 4 31B)

**Toujours transférer d'abord PDF/WORD en images, puis extraire les données.**

```python
# agents/image_extractor.py
import asyncio
import httpx
import base64
from pathlib import Path

# Convertir PDF/DOCX en images
def convert_document_to_images(file_path: str) -> list[bytes]:
    """Convertir PDF ou DOCX en liste d'images PNG"""
    if file_path.endswith('.pdf'):
        import fitz
        doc = fitz.open(file_path)
        images = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom
            images.append(pix.tobytes("png"))
        return images
    elif file_path.endswith('.docx'):
        # Le texte est extrait par python-docx, remis en page dans un PDF
        # en mémoire, puis rastérisé — PyMuPDF suffit, aucune dépendance
        # externe (ni poppler, ni LibreOffice). Cf. services/file_parser.py
        return docx_to_images(file_bytes)

# Extraire données via Gemma 4 31B
async def extract_data_from_images(images: list[bytes], api_key: str) -> dict:
    """
    Envoyer images à Gemma 4 31B pour extraction de données
    API: https://openrouter.ai/google/gemma-4-31b-it:free
    """
    client = httpx.AsyncClient(timeout=30.0)
    results = []
    
    for idx, image_bytes in enumerate(images):
        # Encoder image en base64
        b64_image = base64.b64encode(image_bytes).decode('utf-8')
        
        payload = {
            "model": "google/gemma-4-31b-it:free",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": b64_image
                            }
                        },
                        {
                            "type": "text",
                            "text": """Extrais toutes les données importantes de cette image.
Retourne un JSON structuré avec:
- Texte extrait
- Entités (noms, emails, téléphones, dates)
- Structure/format du document
- Compétences/expériences identifiées
- Toute autre info pertinente
"""
                        }
                    ]
                }
            ]
        }
        
        response = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            json=payload,
            headers={"Authorization": f"Bearer {api_key}"}
        )
        
        if response.status_code == 200:
            content = response.json()["choices"][0]["message"]["content"]
            results.append(json.loads(content))
    
    return {"images_processed": len(images), "extracted_data": results}
```

### 2️⃣ Notation du CV (Gemini 2.5 Flash)

Le scoring se fait en **une seule requête LLM** par CV (`agents/single_shot.py`).
Le prompt système est construit dynamiquement à partir des critères pondérés de
l'offre définis dans `agents/scoring_config.py`.

```python
# agents/single_shot.py — schema demande au modele
{
  "nom_complet": "...", "email": "...", "telephone": "...",
  "scores_criteres": {"stack_technique": 85, "projets_experience": 90, ...},
  "points_forts": [...], "points_faibles": [...],
  "justification": "...", "competences_detectees": [...],
  "annees_experience": 3, "dernier_diplome": "...", "langues_detectees": [...]
}
```

**Le modèle ne calcule jamais le score global.** Il note uniquement chaque
critère de 0 à 100 ; la pondération, les seuils et le statut sont appliqués en
Python, ce qui rend le résultat vérifiable et reproductible.

---

## 🤖 Chaîne de traitement — détail d'implémentation

### Étape 1 — Extraction du texte

`services/file_parser.py` — PyMuPDF pour les PDF, `python-docx` pour les DOCX.
Si `ENABLE_IMAGE_EXTRACTION=true`, le document est d'abord rastérisé puis confié
à Gemma via OpenRouter (`agents/image_extractor.py`).

### Étape 2 — Analyse de la fiche de poste

`agents/jd_analyzer.py` — un appel Gemini extrait `competences_techniques`,
`soft_skills`, `annees_experience_min` et `criteres_eliminatoires`.
Le résultat est mis en cache par offre.

> ⚠️ Constat F-09 de l'audit : ces données sont produites mais ne sont pas
> encore exploitées par le scoring. Les critères éliminatoires ne sont donc
> pas appliqués.

### Étape 3 — Notation par critère

`agents/single_shot.py` — une requête Gemini par CV, prompt construit à partir
de la grille de l'offre.

### Étape 4 — Calcul du score pondéré

`agents/scoring_config.py` — code déterministe, sans LLM :

```python
def compute_score_from_criteres(scores_criteres: dict, config: dict) -> int:
    """score_global = Σ (score_critere × poids_critere / total_poids)"""

def determine_statut(score: int, config: dict) -> str:
    """Qualifié (≥ seuil_qualifie) | À revoir (≥ seuil_rejete) | Rejeté"""
```

Chaque offre définit ses propres critères, pondérations et seuils dans
`OFFRES_CONFIG`. La grille est sélectionnée d'après le titre de l'offre ;
à défaut, une grille générique s'applique.

### Étape 5 — Orchestration du lot

`agents/aggregator.py` — parcourt les CVs, applique un délai entre les appels,
et bascule sur une réponse de repli si l'analyse échoue.

> ⚠️ Constat F-02 de l'audit : ce repli produit aujourd'hui un statut
> « Rejeté », rendant une panne technique indiscernable d'un vrai rejet.

## 🎨 Dashboard Frontend

Le dashboard React présente :

- **Métriques globales** : nombre de CVs analysés, score moyen, nombre de compatibles (> 75%), nombre à rejeter (< 50%)
- **Filtres rapides** : Tous / Score > 75% / 50-75% / Score < 50%
- **Classement candidats** : avec avatar, barre de score colorée et badge statut
- **Panneau détail** : radar SVG des compétences + barres par domaine + résumé IA du profil
- **Export** : bouton déclenchant la génération d'un rapport PDF via l'API

Le composant radar est rendu en SVG natif avec des points calculés en coordonnées polaires sur 5 axes.

---

## 🗄️ Schéma Base de Données (Supabase)

```sql
-- Table des offres d'emploi
CREATE TABLE jobs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  title TEXT NOT NULL,
  description TEXT NOT NULL,
  jd_structured JSONB,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Table des candidats analysés
CREATE TABLE candidates (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id UUID REFERENCES jobs(id),
  name TEXT,
  email TEXT,
  role TEXT,
  score_global INTEGER,
  scores_domaines JSONB,    -- {"React": 95, "Node": 88, ...}
  tag TEXT,
  recommandation TEXT,
  summary TEXT,
  cv_raw TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index pour les requêtes fréquentes
CREATE INDEX idx_candidates_job ON candidates(job_id);
CREATE INDEX idx_candidates_score ON candidates(score_global DESC);
```

---

## 🔌 API Endpoints

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `POST` | `/api/jobs` | Créer une offre avec job description |
| `POST` | `/api/jobs/{job_id}/upload` | Uploader des CVs (multipart, lot) |
| `POST` | `/api/jobs/{job_id}/analyze` | Lancer l'analyse agentique |
| `GET` | `/api/jobs/{job_id}/results` | Récupérer tous les résultats |
| `GET` | `/api/jobs/{job_id}/results/{cand_id}` | Détail d'un candidat |
| `GET` | `/api/jobs/{job_id}/export` | Exporter résultats en CSV |

---

## 🚀 Bonnes pratiques et optimisations

**Performance**
- Traitement des CVs en parallèle avec `asyncio.gather` (jusqu'à 10 CVs simultanés)
- Cache de l'analyse JD pour éviter de la recalculer à chaque CV
- Streaming des réponses Claude pour affichage progressif

**Qualité du scoring**
- Prompts systèmes séparés par agent (extraction / scoring / résumé) pour maximiser la précision
- Validation Pydantic de tous les JSON retournés par Claude
- Fallback gracieux si un CV est illisible ou trop court

**Sécurité**
- Validation du type MIME des fichiers uploadés (PDF/DOCX uniquement)
- Limite de taille par fichier (10 Mo max)
- Clés API (Gemini, OpenRouter, Supabase) stockées côté serveur uniquement, jamais exposées au frontend

---

## 📈 Évolutions possibles

- [ ] Support des CVs en image (OCR via Claude Vision)
- [ ] Mode multi-poste : comparer un candidat sur plusieurs offres
- [ ] Intégration ATS (Workable, Greenhouse) via webhooks
- [ ] Notifications email/Slack quand un candidat dépasse 80%
- [ ] Fine-tuning des critères de scoring par secteur d'activité
- [ ] Rapport PDF auto-généré par candidat

---

## 📄 Licence

MIT — Libre d'utilisation, modification et distribution.

---

*Construit avec Gemini · FastAPI · React · Supabase*
