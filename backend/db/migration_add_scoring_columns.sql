-- ============================================================
-- Migration Supabase — ajout des colonnes de scoring structuré
-- À exécuter dans l'éditeur SQL Supabase :
-- https://supabase.com/dashboard/project/zdhdxdpacpndalomjmhm/sql
-- ============================================================

-- ─── Nouvelles colonnes table candidates ─────────────────────
ALTER TABLE candidates
  ADD COLUMN IF NOT EXISTS telephone              TEXT,
  ADD COLUMN IF NOT EXISTS scores_criteres        JSONB   DEFAULT '{}'::jsonb,
  ADD COLUMN IF NOT EXISTS statut                 TEXT,
  ADD COLUMN IF NOT EXISTS justification          TEXT,
  ADD COLUMN IF NOT EXISTS competences_detectees  JSONB   DEFAULT '[]'::jsonb,
  ADD COLUMN IF NOT EXISTS annees_experience      INTEGER,
  ADD COLUMN IF NOT EXISTS dernier_diplome        TEXT,
  ADD COLUMN IF NOT EXISTS langues_detectees      JSONB   DEFAULT '[]'::jsonb,
  ADD COLUMN IF NOT EXISTS ponderations_appliquees JSONB  DEFAULT '{}'::jsonb,
  ADD COLUMN IF NOT EXISTS seuil_qualifie         INTEGER DEFAULT 70,
  ADD COLUMN IF NOT EXISTS seuil_rejete           INTEGER DEFAULT 50,
  ADD COLUMN IF NOT EXISTS fallback_mode          BOOLEAN DEFAULT false;

-- ─── Index supplémentaires ───────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_candidates_statut  ON candidates(statut);
CREATE INDEX IF NOT EXISTS idx_jobs_created       ON jobs(created_at DESC);

-- ─── Mise à jour du statut pour les candidats existants ──────
-- (basé sur score_global et seuils par défaut 70/50)
UPDATE candidates
SET statut = CASE
  WHEN score_global >= 70 THEN 'Qualifié'
  WHEN score_global >= 50 THEN 'À revoir'
  ELSE 'Rejeté'
END
WHERE statut IS NULL AND score_global IS NOT NULL;

-- ─── Vérification ────────────────────────────────────────────
SELECT column_name, data_type
FROM information_schema.columns
WHERE table_name = 'candidates'
ORDER BY ordinal_position;
