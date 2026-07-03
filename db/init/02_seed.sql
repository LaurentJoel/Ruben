-- ============================================================
-- Données de démonstration (dev). Mots de passe hachés SHA-256.
-- ============================================================

-- Super Admin — email: admin@sante.gov.cm  /  mot de passe: ruben-admin-2026
INSERT INTO super_admins (email, mot_de_passe_hash, nom)
VALUES (
  'admin@sante.gov.cm',
  encode(sha256('ruben-admin-2026'::bytea), 'hex'),
  'Ministère de la Santé Publique'
);

-- Établissements de démonstration (Yaoundé) — mot de passe: ruben2025
WITH ins AS (
  INSERT INTO etablissements (nom, type_etablissement, email, telephone, arrondissement, localisation, mot_de_passe_hash, statut_etablissement)
  VALUES
    ('Hôpital Central de Yaoundé', 'hopital', 'central@ruben.cm', '+237699000001', 'Yaoundé I',
      ST_SetSRID(ST_MakePoint(11.5174, 3.8667), 4326), encode(sha256('ruben2025'::bytea),'hex'), 'valide'),
    ('Clinique de la Cathédrale', 'clinique', 'cathedrale@ruben.cm', '+237699000002', 'Yaoundé II',
      ST_SetSRID(ST_MakePoint(11.5021, 3.8721), 4326), encode(sha256('ruben2025'::bytea),'hex'), 'valide'),
    ('Pharmacie du Centre', 'pharmacie', 'pharmacentre@ruben.cm', '+237699000003', 'Yaoundé III',
      ST_SetSRID(ST_MakePoint(11.5100, 3.8480), 4326), encode(sha256('ruben2025'::bytea),'hex'), 'valide')
  RETURNING id, type_etablissement, nom
)
INSERT INTO etablissement_services (etablissement_id, service_id)
SELECT ins.id, s.id
FROM ins
JOIN services s ON (
  (ins.type_etablissement = 'hopital'  AND s.nom IN ('cardiologie','urgences','médecine générale','pédiatrie','radiologie')) OR
  (ins.type_etablissement = 'clinique' AND s.nom IN ('gynécologie','maternité','pédiatrie','médecine générale')) OR
  (ins.type_etablissement = 'pharmacie' AND s.nom IN ('médecine générale'))
);

INSERT INTO hopitaux_details (etablissement_id, nombre_lits, service_urgences)
SELECT id, 220, TRUE FROM etablissements WHERE email = 'central@ruben.cm';

INSERT INTO pharmacies_details (etablissement_id, garde_permanente)
SELECT id, TRUE FROM etablissements WHERE email = 'pharmacentre@ruben.cm';

-- Stock médicaments de démonstration
INSERT INTO stocks_medicaments (etablissement_id, nom_medicament, quantite, unite, seuil_bas)
SELECT id, 'Paracétamol 500mg', 120, 'boîte', 20 FROM etablissements WHERE email = 'pharmacentre@ruben.cm'
UNION ALL
SELECT id, 'Amoxicilline 500mg', 6, 'boîte', 10 FROM etablissements WHERE email = 'pharmacentre@ruben.cm'
UNION ALL
SELECT id, 'Artéméther-Luméfantrine', 0, 'boîte', 10 FROM etablissements WHERE email = 'pharmacentre@ruben.cm'
UNION ALL
SELECT id, 'Paracétamol 500mg', 40, 'boîte', 20 FROM etablissements WHERE email = 'central@ruben.cm';

-- Stock ressources (sang / oxygène) hôpital
INSERT INTO stocks_ressources (etablissement_id, type_stock, libelle, quantite, unite, seuil_bas)
SELECT id, 'sang', 'O+', 8, 'poche', 5 FROM etablissements WHERE email = 'central@ruben.cm'
UNION ALL
SELECT id, 'oxygene', 'Oxygène médical', 15, 'bouteille', 5 FROM etablissements WHERE email = 'central@ruben.cm';
