# 🤖 Agentic CV Analyzer — README

> Système d'analyse intelligente de CVs avec pipeline agentique IA, scoring automatisé et dashboard interactif.

---

## 📌 Vue d'ensemble

L'**Agentic CV Analyzer** est une application full-stack qui automatise le recrutement en analysant des CVs (PDF/DOCX) par rapport à une fiche de poste, calcule un score de compatibilité multi-critères pour chaque candidat, et présente les résultats dans un dashboard détaillé avec radar de compétences, classement et filtres.

L'architecture repose sur un **pipeline agentique** : chaque CV passe par une chaîne d'agents IA spécialisés (extraction → analyse → scoring → agrégation) orchestrés via l'API Claude.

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
│ Parseur     │    │ Job Description│  ← Claude API
│ de CV       │    │ (extraction    │
│ (structuré) │    │  compétences   │
└──────┬──────┘    │  requises)     │
       │           └───────┬────────┘
       └─────────┬─────────┘
                 ▼
┌────────────────────────────────────┐
│         Agent Scoring              │  ← Claude API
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
| **IA / LLM** | Claude API (`claude-sonnet-4-20250514`) | Analyse, scoring, résumés |
| **Parsing PDF** | PyMuPDF (`fitz`) + Image OCR | Extraction texte des CVs PDF (convertir en images) |
| **Parsing DOCX** | `python-docx` + Image OCR | Extraction texte des CVs Word (convertir en images) |
| **Extraction Données (Images)** | Google Gemma 4 31B (OpenRouter) | Extraction de données à partir d'images [https://openrouter.ai/google/gemma-4-31b-it:free](https://openrouter.ai/google/gemma-4-31b-it:free) |
| **Base de données** | Supabase (PostgreSQL) | Stockage candidats, scores, résultats |
| **Frontend** | React + Tailwind CSS | Dashboard interactif |
| **Charts** | SVG natif / Recharts | Radar compétences, barres de score |
| **Auth** | Supabase Auth | Gestion utilisateurs recruteurs |
| **LLM Principal** | Qwen Qwen3 Coder 480B (OpenRouter) | Tous les autres traitements dans le système [https://openrouter.ai/qwen/qwen3-coder:free](https://openrouter.ai/qwen/qwen3-coder:free) |
| **Déploiement** | Docker + Render / Railway | Containerisation et hébergement |

---

## 📂 Structure du Projet

```
cv-analyzer/
├── backend/
│   ├── main.py                  # Point d'entrée FastAPI
│   ├── agents/
│   │   ├── extractor.py         # Agent extraction PDF/DOCX
│   │   ├── cv_parser.py         # Agent structuration CV
│   │   ├── jd_analyzer.py       # Agent analyse Job Description
│   │   ├── scorer.py            # Agent scoring multi-critères
│   │   ├── summarizer.py        # Agent résumé candidat
│   │   └── aggregator.py        # Agrégateur des résultats agents
│   ├── models/
│   │   ├── candidate.py         # Modèle Pydantic candidat
│   │   └── job.py               # Modèle Pydantic job description
│   ├── services/
│   │   ├── claude_client.py     # Wrapper API Claude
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
- Compte Anthropic (clé API Claude)
- Compte Supabase (gratuit suffisant pour commencer)

### 1. Cloner le dépôt

```bash
git clone https://github.com/votre-org/cv-analyzer.git
cd cv-analyzer
```

### 2. Variables d'environnement

Copier `.env.example` en `.env` et remplir :

```env
# OpenRouter API (pour Gemma 4 31B et Qwen Qwen3 Coder)
OPENROUTER_API_KEY=sk-or-...

# Gemma 4 31B - Extraction de données depuis images
GEMMA_MODEL=google/gemma-4-31b-it:free
GEMMA_API_ENDPOINT=https://openrouter.ai/api/v1/chat/completions

# Qwen Qwen3 Coder - Tous les autres traitements
QWEN_MODEL=qwen/qwen3-coder:free
QWEN_API_ENDPOINT=https://openrouter.ai/api/v1/chat/completions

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
- ⚙️ **Qwen Qwen3 Coder 480B** : Utilisé pour tous les autres traitements du système (parsing, analyse, scoring, agrégation)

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
Qwen Qwen3 Coder 480B (OpenRouter)
Analyse & Traitement système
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
        from docx2pdf import convert
        from PIL import Image
        import pdf2image
        # Convertir DOCX en PDF puis en images
        convert(file_path, file_path.replace('.docx', '.pdf'))
        return convert_pdf_to_images(file_path.replace('.docx', '.pdf'))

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

### 2️⃣ Traitement Principal (Qwen Qwen3 Coder 480B)

**Tous les autres traitements du système utilisent Qwen Qwen3 Coder 480B**

```python
# agents/qwen_processor.py
import httpx
import json

async def process_with_qwen(task: str, data: dict, api_key: str) -> dict:
    """
    Utiliser Qwen Qwen3 Coder 480B pour tous les autres traitements
    API: https://openrouter.ai/qwen/qwen3-coder:free
    
    Tasks:
    - CV parsing & structuration
    - JD analysis & requirements extraction
    - Candidate scoring & evaluation
    - Results aggregation
    """
    client = httpx.AsyncClient(timeout=60.0)
    
    system_prompts = {
        "parse_cv": """Tu es un expert en extraction et structuration de CVs.
Analyse les données extraites et retourne un JSON avec:
- Informations personnelles
- Expériences professionnelles
- Compétences techniques (avec niveaux)
- Formations
- Certifications
""",
        "analyze_jd": """Tu es un expert RH. Analyse la fiche de poste et extrais:
- Titre du poste
- Compétences requises (technique + soft)
- Niveau d'expérience attendu
- Critères de sélection
""",
        "score_candidate": """Tu es un évaluateur RH expert. Score le candidat:
- Score global (0-100)
- Scores par domaine
- Points forts/faibles
- Recommandation (Entretien/Considérer/Rejeter)
""",
        "aggregate_results": """Agrège et synthétise les résultats du pipeline"""
    }
    
    payload = {
        "model": "qwen/qwen3-coder:free",
        "messages": [
            {
                "role": "user",
                "content": json.dumps(data, ensure_ascii=False)
            }
        ],
        "system": system_prompts.get(task, "")
    }
    
    response = await client.post(
        "https://openrouter.ai/api/v1/chat/completions",
        json=payload,
        headers={"Authorization": f"Bearer {api_key}"}
    )
    
    if response.status_code == 200:
        return {"success": True, "result": response.json()["choices"][0]["message"]["content"]}
    else:
        return {"success": False, "error": response.text}
```

---

## 🤖 Pipeline Agentique — Détail d'implémentation

### Étape 1 — Extraction du texte brut

```python
# agents/extractor.py
import fitz  # PyMuPDF

def extract_pdf(file_bytes: bytes) -> str:
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    return "\n".join(page.get_text() for page in doc)

def extract_docx(file_bytes: bytes) -> str:
    from docx import Document
    import io
    doc = Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in doc.paragraphs)
```

### Étape 2 — Analyse de la Job Description

```python
# agents/jd_analyzer.py
SYSTEM_JD = """
Tu es un expert RH. Extrais de la fiche de poste :
- Titre du poste
- Compétences techniques requises (liste avec niveau attendu 0-100)
- Compétences soft skills requises
- Années d'expérience minimales
- Critères éliminatoires
Réponds uniquement en JSON valide.
"""

async def analyze_job_description(jd_text: str, client) -> dict:
    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        system=SYSTEM_JD,
        messages=[{"role": "user", "content": jd_text}]
    )
    return json.loads(response.content[0].text)
```

### Étape 3 — Structuration du CV

```python
# agents/cv_parser.py
SYSTEM_CV = """
Tu es un parseur de CV. Extrais et structure en JSON :
- Nom complet, email, téléphone
- Années d'expérience totales
- Compétences techniques avec niveau estimé (0-100)
- Historique de postes (titre, durée, technologies)
- Formations et certifications
Réponds uniquement en JSON valide.
"""
```

### Étape 4 — Scoring multi-critères

Le scoring utilise Claude pour comparer le CV structuré avec les exigences de la JD et retourner un score global + par domaine :

```python
# agents/scorer.py
SYSTEM_SCORE = """
Tu es un évaluateur RH expert. Compare ce CV avec les exigences du poste.
Retourne un JSON avec :
{
  "score_global": <0-100>,
  "scores_domaines": {
    "<competence>": <0-100>,
    ...
  },
  "points_forts": ["..."],
  "points_faibles": ["..."],
  "tag": "Excellent|Très bon|Bon|Moyen|Insuffisant",
  "recommandation": "Entretien|À considérer|Rejeter"
}
Sois objectif et base-toi uniquement sur les données fournies.
"""

async def score_candidate(cv_data: dict, jd_data: dict, client) -> dict:
    prompt = f"""
    JOB DESCRIPTION ANALYSÉE:
    {json.dumps(jd_data, ensure_ascii=False)}

    CV CANDIDAT:
    {json.dumps(cv_data, ensure_ascii=False)}
    """
    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        system=SYSTEM_SCORE,
        messages=[{"role": "user", "content": prompt}]
    )
    return json.loads(response.content[0].text)
```

### Étape 5 — Orchestration complète

```python
# agents/aggregator.py
async def run_pipeline(cv_file: bytes, cv_ext: str, jd_text: str, client) -> dict:
    # 1. Extraction texte
    raw = extract_pdf(cv_file) if cv_ext == "pdf" else extract_docx(cv_file)

    # 2. Parsing CV en parallèle avec analyse JD
    cv_data, jd_data = await asyncio.gather(
        parse_cv(raw, client),
        analyze_job_description(jd_text, client)
    )

    # 3. Scoring
    score = await score_candidate(cv_data, jd_data, client)

    # 4. Résumé
    summary = await generate_summary(cv_data, score, client)

    return {**cv_data, **score, "summary": summary}
```

---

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
- Clé API Anthropic stockée côté serveur uniquement, jamais exposée au frontend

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

*Construit avec Claude API · FastAPI · React · Supabase*
