-- ============================================================
-- RUBEN Cloud-First — Schéma d'initialisation
-- ============================================================

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ---------- Enumérations ----------
CREATE TYPE type_etablissement AS ENUM ('hopital', 'clinique', 'pharmacie', 'laboratoire');
CREATE TYPE statut_etablissement AS ENUM ('en_attente', 'valide', 'refuse');
CREATE TYPE severite_type AS ENUM ('critique', 'eleve', 'modere', 'faible');
CREATE TYPE tranche_age_type AS ENUM ('0-5', '6-17', '18-34', '35-54', '55+');
CREATE TYPE statut_discussion AS ENUM ('active', 'archivee');
CREATE TYPE type_intention AS ENUM ('diagnostic', 'medicament', 'etablissement', 'service');
CREATE TYPE statut_dataset AS ENUM ('en_traitement', 'en_attente_validation', 'rejete', 'erreur_parsing', 'erreur_embedding');
CREATE TYPE statut_version AS ENUM ('brouillon', 'production', 'archive');
CREATE TYPE type_stock AS ENUM ('medicament', 'sang', 'oxygene');

-- ---------- Utilisateurs finaux ----------
CREATE TABLE users (
    id                     UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    prenom                 TEXT NOT NULL,
    age                    INT NOT NULL CHECK (age >= 0 AND age <= 120),
    arrondissement         TEXT NOT NULL,
    langue_reponse_preferee TEXT,                 -- NULL = auto, 'fr', 'en'
    created_at             TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------- Établissements ----------
CREATE TABLE etablissements (
    id                   UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    nom                  TEXT NOT NULL,
    type_etablissement   type_etablissement NOT NULL,
    email                TEXT UNIQUE NOT NULL,
    telephone            TEXT,
    arrondissement       TEXT NOT NULL,
    localisation         GEOMETRY(Point, 4326) NOT NULL,
    mot_de_passe_hash    TEXT NOT NULL,
    statut_etablissement statut_etablissement NOT NULL DEFAULT 'en_attente',
    kobo_submission_id   TEXT,
    motif_refus          TEXT,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_ets_localisation ON etablissements USING GIST(localisation);
CREATE INDEX idx_ets_statut ON etablissements(statut_etablissement);
CREATE INDEX idx_ets_type ON etablissements(type_etablissement);

-- Tables filles par type (exemple : détails hôpital)
CREATE TABLE hopitaux_details (
    etablissement_id  UUID PRIMARY KEY REFERENCES etablissements(id) ON DELETE CASCADE,
    nombre_lits       INT,
    service_urgences  BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE TABLE pharmacies_details (
    etablissement_id  UUID PRIMARY KEY REFERENCES etablissements(id) ON DELETE CASCADE,
    garde_permanente  BOOLEAN NOT NULL DEFAULT FALSE
);

-- ---------- Services ----------
CREATE TABLE services (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    nom         TEXT UNIQUE NOT NULL,
    description TEXT
);
CREATE INDEX idx_services_nom_trgm ON services USING GIN (nom gin_trgm_ops);

CREATE TABLE etablissement_services (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    etablissement_id UUID NOT NULL REFERENCES etablissements(id) ON DELETE CASCADE,
    service_id       UUID NOT NULL REFERENCES services(id),
    UNIQUE (etablissement_id, service_id)
);

-- ---------- Stocks ----------
CREATE TABLE stocks_medicaments (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    etablissement_id UUID NOT NULL REFERENCES etablissements(id) ON DELETE CASCADE,
    nom_medicament   TEXT NOT NULL,
    quantite         INT NOT NULL DEFAULT 0 CHECK (quantite >= 0),
    unite            TEXT NOT NULL DEFAULT 'boîte',
    seuil_bas        INT NOT NULL DEFAULT 10,
    date_maj         TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (etablissement_id, nom_medicament)
);
CREATE INDEX idx_stock_med_nom_trgm ON stocks_medicaments USING GIN (nom_medicament gin_trgm_ops);

CREATE TABLE stocks_ressources (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    etablissement_id UUID NOT NULL REFERENCES etablissements(id) ON DELETE CASCADE,
    type_stock       type_stock NOT NULL,
    libelle          TEXT NOT NULL,           -- ex : groupe sanguin "O+", "oxygène médical"
    quantite         INT NOT NULL DEFAULT 0 CHECK (quantite >= 0),
    unite            TEXT NOT NULL DEFAULT 'unité',
    seuil_bas        INT NOT NULL DEFAULT 5,
    date_maj         TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (etablissement_id, type_stock, libelle)
);

-- ---------- Discussions & Requêtes ----------
CREATE TABLE discussions (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id      UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    titre        TEXT,
    statut       statut_discussion NOT NULL DEFAULT 'active',
    conversation JSONB NOT NULL DEFAULT '[]',
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_disc_user ON discussions(user_id);
CREATE INDEX idx_disc_statut ON discussions(statut);

CREATE TABLE requetes (
    id                        UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    discussion_id             UUID NOT NULL REFERENCES discussions(id) ON DELETE CASCADE,
    prompt                    TEXT NOT NULL,
    intention                 type_intention NOT NULL,
    age_sujet                 INT,
    poids_sujet_kg            NUMERIC(5,1),
    tranche_age               tranche_age_type,
    diagnostic                TEXT,
    specialite_recommandee    TEXT,
    severite                  severite_type,
    etablissement_recommande_id UUID REFERENCES etablissements(id),
    langue_question           TEXT,
    langue_reponse            TEXT,
    created_at                TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_req_disc ON requetes(discussion_id);
CREATE INDEX idx_req_ets ON requetes(etablissement_recommande_id);
CREATE INDEX idx_req_created ON requetes(created_at);
CREATE INDEX idx_req_intention ON requetes(intention);

-- ---------- Super admins ----------
CREATE TABLE super_admins (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email             TEXT UNIQUE NOT NULL,
    mot_de_passe_hash TEXT NOT NULL,
    nom               TEXT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------- Base de connaissance médicale (RAG) ----------
CREATE TABLE medical_knowledge (
    id         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    contenu    TEXT NOT NULL,
    embedding  VECTOR(768) NOT NULL,
    metadata   JSONB NOT NULL DEFAULT '{}',
    version_id UUID
);
CREATE INDEX idx_mk_embedding ON medical_knowledge USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE TABLE medical_knowledge_staging (
    id         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    contenu    TEXT NOT NULL,
    embedding  VECTOR(768) NOT NULL,
    metadata   JSONB NOT NULL DEFAULT '{}',
    dataset_id UUID
);

CREATE TABLE datasets_medicaux (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    nom_fichier   TEXT NOT NULL,
    langue        TEXT NOT NULL,
    statut        statut_dataset NOT NULL DEFAULT 'en_traitement',
    rapport_qualite JSONB,
    uploaded_by   UUID REFERENCES super_admins(id),
    uploaded_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE versions_base_connaissance (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    dataset_id     UUID REFERENCES datasets_medicaux(id),
    langue         TEXT NOT NULL,
    statut         statut_version NOT NULL DEFAULT 'brouillon',
    rapport_qualite JSONB,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------- Paramètres système ----------
CREATE TABLE parametres_systeme (
    cle    TEXT PRIMARY KEY,
    valeur TEXT NOT NULL
);
INSERT INTO parametres_systeme (cle, valeur) VALUES
    ('langue_reference_active', 'fr'),
    ('epidemic_alert_threshold', '25');

-- ---------- Trigger updated_at ----------
CREATE OR REPLACE FUNCTION touch_updated_at()
RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = now(); RETURN NEW; END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_ets_updated
BEFORE UPDATE ON etablissements
FOR EACH ROW EXECUTE FUNCTION touch_updated_at();

-- ---------- Services de référence ----------
INSERT INTO services (nom, description) VALUES
    ('cardiologie', 'Maladies du cœur et des vaisseaux'),
    ('pédiatrie', 'Médecine des enfants'),
    ('gynécologie', 'Santé de la femme'),
    ('médecine générale', 'Soins primaires'),
    ('urgences', 'Prise en charge des urgences'),
    ('pneumologie', 'Maladies respiratoires'),
    ('gastro-entérologie', 'Système digestif'),
    ('neurologie', 'Système nerveux'),
    ('infectiologie', 'Maladies infectieuses'),
    ('ORL', 'Oreilles, nez, gorge'),
    ('dermatologie', 'Maladies de la peau'),
    ('ophtalmologie', 'Santé des yeux'),
    ('radiologie', 'Imagerie médicale'),
    ('laboratoire d''analyses', 'Analyses biologiques'),
    ('maternité', 'Suivi de grossesse et accouchement');
