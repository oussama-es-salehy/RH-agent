-- ============================================================
-- Schéma Supabase — Pipeline de scoring CVs FEKRA Group
-- À exécuter une seule fois dans l'éditeur SQL Supabase
-- ============================================================

-- Extension UUID
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ─── Table : offres d'emploi ─────────────────────────────────
CREATE TABLE IF NOT EXISTS jobs (
  id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  title        TEXT        NOT NULL,
  description  TEXT        NOT NULL,
  jd_structured JSONB,
  created_at   TIMESTAMPTZ DEFAULT NOW()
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
  score_global         INTEGER,
  scores_criteres      JSONB   DEFAULT '{}'::jsonb,
  scores_domaines      JSONB   DEFAULT '{}'::jsonb,  -- alias compat legacy
  statut               TEXT,   -- Qualifié | À revoir | Rejeté
  tag                  TEXT,   -- Excellent | Très bon | Bon | Moyen | Insuffisant
  recommandation       TEXT,   -- Entretien | À considérer | Rejeter

  -- Détails qualitatifs
  summary              TEXT,
  justification        TEXT,
  points_forts         JSONB   DEFAULT '[]'::jsonb,
  points_faibles       JSONB   DEFAULT '[]'::jsonb,

  -- Enrichissement CV
  competences_detectees JSONB  DEFAULT '[]'::jsonb,
  annees_experience     INTEGER,
  dernier_diplome       TEXT,
  langues_detectees     JSONB  DEFAULT '[]'::jsonb,

  -- Méta scoring
  ponderations_appliquees JSONB DEFAULT '{}'::jsonb,
  seuil_qualifie          INTEGER DEFAULT 70,
  seuil_rejete            INTEGER DEFAULT 50,
  fallback_mode           BOOLEAN DEFAULT false,

  cv_raw       TEXT,
  created_at   TIMESTAMPTZ DEFAULT NOW()
);

-- ─── Index ──────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_candidates_job     ON candidates(job_id);
CREATE INDEX IF NOT EXISTS idx_candidates_score   ON candidates(score_global DESC NULLS LAST);
CREATE INDEX IF NOT EXISTS idx_candidates_statut  ON candidates(statut);
CREATE INDEX IF NOT EXISTS idx_jobs_created       ON jobs(created_at DESC);

-- ─── Row Level Security (RLS) — désactivé pour service key ──
-- Activer seulement si accès public (anon key)
-- ALTER TABLE jobs       ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE candidates ENABLE ROW LEVEL SECURITY;
