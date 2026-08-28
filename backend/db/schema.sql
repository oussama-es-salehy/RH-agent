-- ============================================================
-- Schéma Supabase — Pipeline de scoring CVs FEKRA Group
-- À exécuter une seule fois dans l'éditeur SQL Supabase.
--
-- Les noms de colonnes correspondent exactement à ce qu'écrit et relit
-- services/supabase_client.py. Toute renommage casse la persistance.
-- ============================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ─── Table : offres d'emploi ─────────────────────────────────
CREATE TABLE IF NOT EXISTS jobs (
  id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  title         TEXT        NOT NULL,
  description   TEXT        NOT NULL,
  jd_structured JSONB,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─── Table : candidats scorés ───────────────────────────────
CREATE TABLE IF NOT EXISTS candidates (
  id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id       UUID        NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,

  -- Identité
  name         TEXT,
  email        TEXT,
  telephone    TEXT,
  role         TEXT,

  -- Scoring structuré
  score_global         INTEGER CHECK (score_global BETWEEN 0 AND 100),
  scores_criteres      JSONB   NOT NULL DEFAULT '{}'::jsonb,
  scores_domaines      JSONB   NOT NULL DEFAULT '{}'::jsonb,  -- alias compat frontend
  statut               TEXT,   -- Qualifié | À revoir | Rejeté
  tag                  TEXT,   -- Excellent | Très bon | Bon | Moyen | Insuffisant
  recommandation       TEXT,   -- Entretien | À considérer | Rejeter

  -- Détails qualitatifs
  summary              TEXT,
  justification        TEXT,
  points_forts         JSONB   NOT NULL DEFAULT '[]'::jsonb,
  points_faibles       JSONB   NOT NULL DEFAULT '[]'::jsonb,

  -- Enrichissement CV
  competences_detectees JSONB  NOT NULL DEFAULT '[]'::jsonb,
  annees_experience     INTEGER,
  dernier_diplome       TEXT,
  langues_detectees     JSONB  NOT NULL DEFAULT '[]'::jsonb,

  -- Méta scoring
  ponderations_appliquees JSONB   NOT NULL DEFAULT '{}'::jsonb,
  seuil_qualifie          INTEGER DEFAULT 70,
  seuil_rejete            INTEGER DEFAULT 50,
  fallback_mode           BOOLEAN NOT NULL DEFAULT false,

  cv_raw       TEXT,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─── Index ──────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_candidates_job    ON candidates(job_id);
CREATE INDEX IF NOT EXISTS idx_candidates_score  ON candidates(score_global DESC NULLS LAST);
CREATE INDEX IF NOT EXISTS idx_candidates_statut ON candidates(statut);
CREATE INDEX IF NOT EXISTS idx_jobs_created      ON jobs(created_at DESC);

-- ─── Row Level Security ─────────────────────────────────────
-- La clé utilisée par le backend est de type service_role : elle contourne
-- RLS, l'API continue donc de fonctionner normalement.
-- Activer RLS sans créer de policy ferme l'accès direct via la clé anon,
-- qui autrement permettrait de lire tous les candidats depuis un navigateur.
ALTER TABLE jobs       ENABLE ROW LEVEL SECURITY;
ALTER TABLE candidates ENABLE ROW LEVEL SECURITY;

-- ⚠️ Rappel (constat F-06) : le backend lui-même n'a aucune authentification.
-- RLS protège la base d'un accès direct, pas l'API FastAPI qui reste ouverte.
