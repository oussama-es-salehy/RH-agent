-- ============================================================
-- Schéma Supabase — Notation de CVs par grille d'évaluation
--
-- Principe structurant : la grille (ce qui compte et combien)
-- appartient au recruteur, les notes brutes (0-100 par critère)
-- appartiennent à l'IA. Le SCORE GLOBAL N'EXISTE NULLE PART EN
-- BASE : il est recalculé à la lecture depuis les notes brutes et
-- les poids courants. C'est ce qui rend un changement de
-- pondération gratuit et impossible à périmer.
--
-- À exécuter une seule fois dans l'éditeur SQL Supabase.
-- ============================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Les anciennes tables sont remplacées (reprise à zéro validée).
DROP TABLE IF EXISTS candidates CASCADE;
DROP TABLE IF EXISTS evaluations CASCADE;
DROP TABLE IF EXISTS candidatures CASCADE;
DROP TABLE IF EXISTS job_criteres CASCADE;

-- ─── Offres ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS jobs (
  id             UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  title          TEXT        NOT NULL,
  description    TEXT        NOT NULL,
  jd_structured  JSONB,
  -- Note à partir de laquelle un dossier est considéré comme retenu.
  seuil          INTEGER     NOT NULL DEFAULT 70 CHECK (seuil BETWEEN 0 AND 100),
  -- Incrémentée UNIQUEMENT quand l'ensemble des critères change
  -- (ajout, retrait, reformulation de la consigne donnée à l'IA).
  -- Un changement de poids ou de seuil ne la touche pas.
  grille_version INTEGER     NOT NULL DEFAULT 1,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE jobs ADD COLUMN IF NOT EXISTS seuil          INTEGER NOT NULL DEFAULT 70;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS grille_version INTEGER NOT NULL DEFAULT 1;

-- ─── Grille : les critères d'une offre ──────────────────────
-- Écrite exclusivement par le recruteur. L'IA n'y touche jamais.
CREATE TABLE job_criteres (
  id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id        UUID        NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,

  cle           TEXT        NOT NULL,   -- identifiant stable, sert de clé côté IA
  libelle       TEXT        NOT NULL,   -- affiché ; modifiable sans réévaluation
  description   TEXT        NOT NULL,   -- consigne donnée à l'IA ; modifiable AVEC réévaluation
  poids         INTEGER     NOT NULL DEFAULT 10 CHECK (poids >= 0),  -- relatif, pas besoin de totaliser 100
  ordre         INTEGER     NOT NULL DEFAULT 0,

  -- Incrémentée à chaque reformulation de `description`. Les évaluations
  -- produites sous une version antérieure restent valables et comptées,
  -- mais sont signalées comme répondant à une consigne périmée.
  description_version INTEGER NOT NULL DEFAULT 1,

  -- Un critère retiré est désactivé, jamais supprimé : ses anciennes
  -- notes doivent rester lisibles pour expliquer une décision passée.
  actif         BOOLEAN     NOT NULL DEFAULT TRUE,
  desactive_le  TIMESTAMPTZ,

  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  UNIQUE (job_id, cle)
);

-- ─── Candidatures : une personne × une offre ────────────────
-- Le dédoublonnage est garanti par la base, pas par le code appelant.
CREATE TABLE candidatures (
  id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id        UUID        NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,

  -- E-mail normalisé si disponible, sinon "sha256:<empreinte du fichier>".
  empreinte     TEXT        NOT NULL,

  nom           TEXT,
  email         TEXT,
  telephone     TEXT,

  -- Texte extrait, conservé pour permettre une réévaluation partielle
  -- ou la reprise d'un échec sans redemander le fichier.
  cv_texte      TEXT,
  cv_hash       TEXT,
  canaux        JSONB       NOT NULL DEFAULT '[]'::jsonb,  -- traces des arrivées successives

  -- État TECHNIQUE du traitement. Ne porte aucun jugement sur le candidat :
  -- une panne ne doit jamais être confondue avec un refus.
  etat          TEXT        NOT NULL DEFAULT 'en_attente'
                            CHECK (etat IN ('en_attente', 'evaluee', 'echec')),
  tentatives    INTEGER     NOT NULL DEFAULT 0,
  derniere_erreur TEXT,

  -- Version de grille sous laquelle la candidature a été évaluée.
  grille_version INTEGER,

  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  evaluee_le    TIMESTAMPTZ,

  -- Une même candidature ne peut exister qu'une fois par offre,
  -- quel que soit le canal par lequel elle arrive.
  UNIQUE (job_id, empreinte)
);

-- ─── Évaluations : une note brute par critère ───────────────
-- C'EST LA TABLE QUI REND LE RECALCUL GRATUIT.
-- `note` ne contient aucune pondération : elle reste valable quel
-- que soit le poids que le recruteur donnera plus tard au critère.
CREATE TABLE evaluations (
  id             UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  candidature_id UUID        NOT NULL REFERENCES candidatures(id) ON DELETE CASCADE,
  critere_id     UUID        NOT NULL REFERENCES job_criteres(id) ON DELETE CASCADE,

  niveau         INTEGER     NOT NULL CHECK (niveau BETWEEN 0 AND 5),  -- échelle ancrée
  note           INTEGER     NOT NULL CHECK (note BETWEEN 0 AND 100),  -- niveau × 20
  justification  TEXT        NOT NULL DEFAULT '',

  -- Traçabilité : permet d'expliquer un écart entre deux passages
  -- et de repérer une note produite sous une consigne depuis reformulée.
  modele              TEXT,
  prompt_version      TEXT,
  grille_version      INTEGER,
  description_version INTEGER NOT NULL DEFAULT 1,
  evalue_le      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  UNIQUE (candidature_id, critere_id)
);

-- ─── Index ──────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_criteres_job     ON job_criteres(job_id, ordre);
CREATE INDEX IF NOT EXISTS idx_cand_job         ON candidatures(job_id);
CREATE INDEX IF NOT EXISTS idx_cand_etat        ON candidatures(job_id, etat);
CREATE INDEX IF NOT EXISTS idx_eval_candidature ON evaluations(candidature_id);
CREATE INDEX IF NOT EXISTS idx_eval_critere     ON evaluations(critere_id);
CREATE INDEX IF NOT EXISTS idx_jobs_created     ON jobs(created_at DESC);

-- ─── Row Level Security ─────────────────────────────────────
-- La clé du backend est de type service_role : elle contourne RLS.
-- Activer RLS sans policy ferme l'accès direct via la clé anon.
--
-- ⚠️ Rappel : l'API FastAPI elle-même n'a toujours aucune
-- authentification. La grille étant désormais une donnée modifiable
-- qui réordonne les classements, ce point mérite d'être traité.
ALTER TABLE jobs         ENABLE ROW LEVEL SECURITY;
ALTER TABLE job_criteres ENABLE ROW LEVEL SECURITY;
ALTER TABLE candidatures ENABLE ROW LEVEL SECURITY;
ALTER TABLE evaluations  ENABLE ROW LEVEL SECURITY;
