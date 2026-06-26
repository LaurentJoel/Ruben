-- Extensions
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS vector;

-- Enumerations
CREATE TYPE type_etablissement AS ENUM ('hopital', 'clinique', 'pharmacie', 'laboratoire');
CREATE TYPE statut_etablissement AS ENUM ('en_attente', 'valide', 'refuse');
CREATE TYPE severite_type AS ENUM ('critique', 'eleve', 'modere', 'faible');
CREATE TYPE tranche_age_type AS ENUM ('0-17', '18-24', '25-34', '35-44', '45-54', '55+');
CREATE TYPE sexe_type AS ENUM ('masculin', 'feminin');

-- Tables
CREATE TABLE etablissements (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nom            TEXT NOT NULL,
    type           type_etablissement NOT NULL,
    adresse        TEXT NOT NULL,
    localisation   GEOMETRY(Point, 4326) NOT NULL,
    telephone      TEXT,
    email          TEXT UNIQUE NOT NULL,
    horaires       JSONB NOT NULL DEFAULT '{}',
    statut         statut_etablissement NOT NULL DEFAULT 'en_attente',
    validated_at   TIMESTAMPTZ,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_etablissements_localisation ON etablissements USING GIST(localisation);
CREATE INDEX idx_etablissements_statut ON etablissements(statut);

CREATE TABLE services (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nom         TEXT UNIQUE NOT NULL,
    description TEXT
);

CREATE TABLE etablissement_services (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    etablissement_id     UUID NOT NULL REFERENCES etablissements(id) ON DELETE CASCADE,
    service_id           UUID NOT NULL REFERENCES services(id),
    disponible           BOOLEAN NOT NULL DEFAULT TRUE,
    horaires_specifiques JSONB,
    UNIQUE(etablissement_id, service_id)
);

CREATE TABLE comptes_ets (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    etablissement_id     UUID NOT NULL REFERENCES etablissements(id) ON DELETE CASCADE,
    email                TEXT UNIQUE NOT NULL,
    password_hash        TEXT NOT NULL,
    must_change_password BOOLEAN NOT NULL DEFAULT TRUE,
    failed_attempts      INT NOT NULL DEFAULT 0,
    locked_until         TIMESTAMPTZ
);

CREATE TABLE requetes (
    id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prompt                      TEXT NOT NULL,
    tranche_age                 tranche_age_type NOT NULL,
    sexe                        sexe_type NOT NULL,
    localisation                GEOMETRY(Point, 4326) NOT NULL,
    diagnostic                  TEXT,
    specialite_recommandee      TEXT,
    severite                    severite_type,
    medicaments_suggeres        JSONB,
    etablissement_recommande_id UUID REFERENCES etablissements(id),
    conversation                JSONB NOT NULL DEFAULT '[]',
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_requetes_created_at ON requetes(created_at);
CREATE INDEX idx_requetes_etablissement ON requetes(etablissement_recommande_id);

CREATE TABLE medical_knowledge (
    id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content   TEXT NOT NULL,
    embedding VECTOR(768) NOT NULL,
    metadata  JSONB NOT NULL DEFAULT '{}',
    source    TEXT NOT NULL CHECK (source IN ('kaggle', 'etablissement'))
);
CREATE INDEX idx_medical_knowledge_embedding
    ON medical_knowledge USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);
CREATE INDEX idx_medical_knowledge_source ON medical_knowledge(source);

-- Trigger updated_at
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_etablissements_updated_at
BEFORE UPDATE ON etablissements
FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- Services médicaux de référence
INSERT INTO services (nom, description) VALUES
    ('cardiologie',         'Maladies du cœur et des vaisseaux sanguins'),
    ('neurologie',          'Maladies du système nerveux'),
    ('infectiologie',       'Maladies infectieuses et tropicales'),
    ('pneumologie',         'Maladies des poumons et des voies respiratoires'),
    ('gastro_enterologie',  'Maladies du système digestif'),
    ('chirurgie_digestive', 'Chirurgie des organes digestifs'),
    ('medecine_generale',   'Médecine générale et soins primaires'),
    ('ORL',                 'Maladies des oreilles, du nez et de la gorge'),
    ('pediatrie',           'Médecine des enfants et adolescents'),
    ('gynecologie',         'Santé de la femme'),
    ('urgences',            'Prise en charge des urgences médicales'),
    ('radiologie',          'Imagerie médicale et diagnostique'),
    ('biologie',            'Analyses biologiques et examens de laboratoire'),
    ('pharmacie',           'Dispensation de médicaments et conseils pharmaceutiques');
