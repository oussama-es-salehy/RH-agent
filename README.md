# 🤖 Notation de candidatures par grille d'évaluation

Chaque offre d'emploi porte **sa propre grille** : le recruteur définit les critères,
leur importance relative et le seuil de sélection. L'IA ne fait que remplir cette
grille à partir du CV.

---

## 📌 Le principe qui structure tout

> **L'IA ne choisit pas les critères, elle les remplit.**
> Le recruteur décide de ce qui compte et de combien ça compte.

Ces deux responsabilités sont séparées dans l'architecture, pas seulement dans la
documentation :

| Responsabilité | Où elle vit | Qui peut l'écrire |
|---|---|---|
| **Ce qui compte** (critères, poids, seuil) | tables `jobs` / `job_criteres` | le recruteur, via `api/routes_grille.py` |
| **Ce que vaut le candidat** (notes 0-100 + justification) | table `evaluations` | l'IA, via `agents/evaluator.py` |
| **Le calcul** (moyenne pondérée, statut) | `services/scoring.py` | personne — fonctions pures |

`agents/evaluator.py` reçoit la grille en paramètre, ne lit aucune configuration, et sa
réponse est **filtrée contre la liste des clés autorisées** : un critère inventé est
jeté, un critère oublié devient un trou explicite. Le modèle ne *peut pas*
structurellement ajouter ou supprimer un critère.

---

## ⚡ Pourquoi changer une pondération ne coûte rien

**Aucun score global n'est stocké, nulle part.** On persiste une note brute par
candidature *et par critère* :

| candidature | critère | note | justification |
|---|---|---|---|
| Salma B. | expérience | 80 | « 4 ans en contrôle de gestion chez… » |
| Salma B. | diplôme | 60 | « Bac+5 gestion, sans spécialisation finance » |

Ces notes ne contiennent aucune pondération : « 80 sur l'expérience » reste vrai que
l'expérience pèse 10 % ou 50 %. Le score est une moyenne pondérée recalculée **à chaque
lecture** par `services/scoring.py`.

Changer un poids ou le seuil, c'est donc :
- **0 appel IA**, **0 écriture** sur les évaluations ;
- un classement réordonné au prochain affichage ;
- aucune donnée qui puisse être périmée, puisqu'il n'existe aucune copie du score.

L'écran de configuration recalcule même l'aperçu localement (`frontend/src/lib/scoring.js`)
pendant qu'on déplace un curseur, sans aller-retour réseau.

---

## 🧭 Les règles tenues par le code

| Exigence | Comment elle est garantie | Test |
|---|---|---|
| Changer un poids est gratuit | aucun score stocké, recalcul à la lecture | `test_changer_un_poids_reordonne_sans_toucher_aux_evaluations` |
| L'IA ne dévie pas de la grille | réponse filtrée contre les clés autorisées ; échelle ancrée 0-5 imposée | `test_un_critere_invente_est_ignore_un_oubli_reste_un_trou` |
| Un critère ajouté ne casse rien | note absente = **trou**, jamais un zéro ; le score se normalise sur les critères évalués | `test_critere_ajoute_cree_un_trou_pas_un_zero` |
| Un critère retiré reste explicable | désactivé, jamais supprimé ; notes lisibles dans `criteres_archives` | `test_retirer_un_critere_est_gratuit_et_conserve_l_historique` |
| Un score ne décide de rien | statut déduit à la lecture ; aucune suppression automatique | `test_un_dossier_sous_le_seuil_reste_entierement_consultable` |
| Pas de doublon | contrainte `UNIQUE (job_id, empreinte)` en base | `test_une_candidature_n_existe_qu_une_fois_par_offre` |
| Un candidat, plusieurs offres | la candidature porte l'offre, les notes portent la candidature | `test_un_candidat_sur_deux_offres_obtient_deux_notes_independantes` |
| Une panne ne bloque pas le lot | état technique distinct du jugement ; reprise sans réupload | `test_une_panne_n_arrete_pas_le_lot` |

```bash
cd backend && python -m pytest tests/ -q     # 31 tests, sans base ni appel IA
```

### Reproductibilité

L'IA rend un **niveau sur une échelle ancrée** (0 = aucune preuve … 5 = dépasse
largement), converti en note /100. Une échelle courte se rejoue bien plus
stablement qu'une note libre sur 100 — et 73 contre 76 n'aurait de toute façon aucune
signification. Le modèle, la version du prompt et la version de la grille sont
enregistrés avec chaque note pour pouvoir expliquer un écart entre deux passages.

La structure est totalement déterministe (mêmes critères, même échelle, même
arithmétique) ; seule la note brute peut encore varier de quelques points.

### Gratuit ou réévaluation ?

| Action | Coût |
|---|---|
| Modifier un poids, le seuil, un libellé, l'ordre | **gratuit**, effet immédiat |
| Retirer un critère | **gratuit** — il sort du calcul, ses notes restent lisibles |
| Ajouter un critère | réévaluation — **du seul critère manquant**, pas du CV entier |
| Reformuler la consigne donnée à l'IA | notes signalées « consigne modifiée », toujours comptées |

Aucune réévaluation ne part automatiquement : le nombre exact d'appels est annoncé
avant, l'action reste au recruteur.

---

## 🏗️ Architecture

```
backend/
├── models/job.py              Schémas de la grille (critères, poids, seuil)
├── services/
│   ├── scoring.py             ⭐ Calcul pondéré — fonctions pures, sans I/O ni IA
│   ├── repository.py          Règles métier : grille, dédoublonnage, classement
│   ├── supabase_client.py     Accès Supabase
│   ├── gemini_client.py       Appels Gemini (JSON strict)
│   └── file_parser.py         PDF/DOCX → texte
├── agents/
│   ├── evaluator.py           ⭐ Remplit la grille — ne la choisit jamais
│   ├── aggregator.py          Ingestion puis évaluation, échecs isolés
│   ├── grille_templates.py    Modèles pré-remplis (Généraliste, Finance, Développement, vierge)
│   └── jd_analyzer.py         Analyse de la fiche de poste
├── api/
│   ├── routes_grille.py       ⭐ Seules routes autorisées à écrire la grille
│   ├── routes_results.py      Classement, fiche candidat, export CSV
│   ├── routes_upload.py       Réception des CV
│   └── routes_analyze.py      Analyse d'un lot, reprises
└── db/schema.sql              Schéma Supabase

frontend/src/
├── lib/scoring.js             Miroir du calcul, pour l'aperçu local
└── components/
    ├── GrilleEditor.jsx       Critères, poids, seuil (contrôlé)
    ├── GrillePage.jsx         Écran de configuration + classement en direct
    ├── Dashboard.jsx          Classement et décomposition d'une note
    └── CandidateList.jsx      Liste avec marque visuelle du seuil
```

### Modèle de données

```
jobs ──┬── job_criteres      (la grille : cle, libelle, description, poids, actif)
       └── candidatures      (une personne × une offre ; UNIQUE job_id+empreinte)
                └── evaluations   (une note brute par critère ; UNIQUE cand+critere)
```

Aucune colonne `score` ni `statut` : ils n'existent qu'en mémoire, le temps d'un affichage.

### États d'une candidature

L'état **technique** est distinct du jugement — une panne n'est jamais un refus :

- `en_attente` — texte extrait, évaluation à faire
- `evaluee` — notes disponibles ; le statut (Retenu / Sous le seuil) se déduit du score
- `echec` — évaluation impossible, erreur conservée, **relançable sans réupload**

---

## 🔌 API

| Méthode | Route | Effet |
|---|---|---|
| `GET` | `/api/grille/modeles` | Modèles de grille pré-remplis |
| `GET` | `/api/jobs/{id}/grille` | Grille, pourcentages, impact courant |
| `PUT` | `/api/jobs/{id}/grille` | Pose la grille complète, **annonce** l'impact sans rien déclencher |
| `PATCH` | `/api/jobs/{id}/poids` | **Gratuit** — réordonne sans réévaluer |
| `PATCH` | `/api/jobs/{id}/seuil` | **Gratuit** — statuts redéduits à la lecture |
| `POST` | `/api/jobs/{id}/upload` | Réception des CV |
| `POST` | `/api/jobs/{id}/analyze` | Ingestion (dédoublonnage) puis évaluation |
| `POST` | `/api/jobs/{id}/reevaluer` | Reprend les échecs, comble les critères ajoutés |
| `GET` | `/api/jobs/{id}/results` | Classement recalculé |
| `GET` | `/api/jobs/{id}/results/{cid}` | Décomposition critère par critère |
| `GET` | `/api/jobs/{id}/export` | CSV, une colonne de note brute par critère |

---

## ⚙️ Installation

### Prérequis

- Python 3.11+, Node.js 18+
- Clé API Google AI Studio (Gemini)
- Compte Supabase (le mode mémoire fonctionne sans, mais ne persiste rien)

### 1. Variables d'environnement

Copier `.env.example` en `.env` :

```env
GEMINI_API_KEY=...
GEMINI_MODEL=gemini-2.5-flash

SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_KEY=eyJ...

MAX_CVS_PER_BATCH=50
ENABLE_IMAGE_EXTRACTION=false
```

⚠️ `.env` ne doit jamais être versionné ni partagé : une clé exposée est révoquée
automatiquement par Google.

### 2. Base de données

Exécuter **une seule fois** `backend/db/schema.sql` dans l'éditeur SQL Supabase.

### 3. Lancer

```bash
cd backend && pip install -r requirements.txt && uvicorn main:app --reload --port 8000
cd frontend && npm install && npm run dev
```

Ou `docker-compose up --build` → `http://localhost:3000`.

---

## ⚠️ Limites connues

- **Aucune authentification** sur l'API. La grille étant désormais une donnée
  modifiable qui réordonne les classements, quiconque atteint l'API peut réécrire
  les critères. RLS protège la base d'un accès direct, pas l'API FastAPI.
- **Fichiers en mémoire** entre l'upload et l'analyse : un redémarrage entre les deux
  les perd. Après extraction, le texte est persisté — les reprises, elles, sont sûres.
- **Dédoublonnage** par e-mail normalisé, avec repli sur l'empreinte du fichier. Deux
  CV différents d'une même personne sans e-mail lisible coexisteront.
