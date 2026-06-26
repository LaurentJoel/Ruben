# RUBEN — Plateforme d'Orientation Médicale Intelligente

RUBEN guide un utilisateur de la description de ses symptômes vers l'établissement de santé le plus adapté près de lui.

Le système combine trois capacités dans un pipeline cohérent :
- **RAG sémantique** — recherche de similarité sur une base de connaissances médicales (pgvector)
- **Arbre de décision médical** — raisonnement structuré sur les symptômes
- **Recherche géospatiale** — PostGIS pour trouver les établissements validés à proximité

Toute l'inférence IA tourne **localement via Ollama** (Mistral + nomic-embed-text). Aucune donnée de santé ne quitte le serveur.

---

## Architecture

```
ruben/
├── backend/           # FastAPI (Python 3.11)
├── frontend/          # React + Vite + TypeScript
├── pipeline_kaggle/   # Script d'ingestion du dataset médical
├── db/init/           # Script SQL d'initialisation PostgreSQL
└── docker-compose.yml
```

### Services Docker

| Service | Image / Build | Port | Rôle |
|---|---|---|---|
| `db` | `pgvector/pgvector:pg16` | 5432 | PostgreSQL + PostGIS + pgvector |
| `backend` | `./backend` | 8000 | API FastAPI async |
| `frontend` | `./frontend` | 3000 | App React (hot reload) |
| `pipeline-kaggle` | `./pipeline_kaggle` | — | Ingestion one-shot du dataset Kaggle |

Ollama tourne **sur la machine hôte** (hors Docker) et est accessible depuis les conteneurs via `host.docker.internal:11434`.

---

## Prérequis

- **Docker** ≥ 24 et **Docker Compose** ≥ 2.24
- **Ollama** installé et en cours d'exécution sur la machine hôte
  - Téléchargement : https://ollama.com
- **Git**
- (Optionnel) **Python 3.11+** si vous souhaitez lancer les tests sans Docker

---

## Installation et lancement

### 1. Cloner le dépôt

```bash
git clone https://github.com/LaurentJoel/Ruben.git
cd Ruben
```

### 2. Lancer Ollama et télécharger les modèles

Dans un terminal **séparé**, démarrez Ollama :

```bash
ollama serve
```

Puis téléchargez les deux modèles requis (à faire une seule fois) :

```bash
ollama pull mistral
ollama pull nomic-embed-text
```

Vérifiez qu'Ollama répond :

```bash
curl http://localhost:11434/api/tags
```

### 3. Configurer les variables d'environnement

```bash
cp .env.example .env
```

Ouvrez `.env` et renseignez au minimum :

```bash
# Générez une clé aléatoire forte (32+ caractères)
JWT_SECRET=votre-secret-jwt-ici

# Secret partagé avec KoboToolbox (peut rester inchangé si vous n'utilisez pas KoboToolbox)
KOBO_WEBHOOK_SECRET=votre-secret-kobo-ici
```

Pour générer un `JWT_SECRET` sécurisé :

```bash
# Linux / macOS
openssl rand -hex 32

# PowerShell
[System.Web.Security.Membership]::GeneratePassword(48, 8)
# ou
python -c "import secrets; print(secrets.token_hex(32))"
```

### 4. Ajouter le dataset médical Kaggle

Téléchargez le fichier `Diseases_and_Symptoms_dataset.csv` depuis Kaggle et placez-le dans :

```
pipeline_kaggle/data/Diseases_and_Symptoms_dataset.csv
```

> **Dataset suggéré :** [Disease Symptom Prediction](https://www.kaggle.com/datasets/itachi9604/disease-symptom-description-dataset)
>
> Le fichier doit contenir au minimum les colonnes : `symptom_1` … `symptom_5`, `disease`, `specialty`, `severity`, `drug_1` … `drug_3`.
> Si votre CSV a des noms de colonnes différents, adaptez `keep_cols` dans `pipeline_kaggle/main.py`.

### 5. Démarrer tous les services

```bash
docker compose up --build
```

Au premier lancement :
1. PostgreSQL s'initialise avec le schéma complet (extensions, tables, index, données de référence)
2. Le backend démarre une fois la DB prête
3. Le pipeline Kaggle s'exécute automatiquement et ingère le dataset dans pgvector (peut prendre plusieurs minutes selon la taille du CSV)
4. Le frontend démarre avec hot reload

### 6. Accéder à l'application

| Interface | URL |
|---|---|
| Application utilisateur | http://localhost:3000 |
| Documentation API (Swagger) | http://localhost:8000/docs |
| API ReDoc | http://localhost:8000/redoc |
| Health check | http://localhost:8000/health |

---

## Comptes et authentification

### Utilisateur (grand public)
Aucun compte requis. L'application est accessible directement sur http://localhost:3000.

### Responsable d'établissement
Les comptes Responsable sont créés automatiquement lors de la réception d'un webhook KoboToolbox (`POST /webhook/kobo`).

Pour créer un compte de test manuellement, connectez-vous à la DB :

```bash
docker exec -it ruben_db psql -U ruben_user -d ruben_db
```

```sql
-- 1. Créer un établissement de test
INSERT INTO etablissements (nom, type, adresse, localisation, email, statut)
VALUES (
  'Hôpital Central Test',
  'hopital',
  '1 Avenue de la Santé, Dakar',
  ST_SetSRID(ST_MakePoint(-17.4467, 14.6928), 4326),
  'responsable@test.com',
  'en_attente'
);

-- 2. Créer le compte Responsable (mot de passe : Test1234!)
-- SHA-256 de "Test1234!" = généré ci-dessous
INSERT INTO comptes_ets (etablissement_id, email, password_hash, must_change_password)
SELECT id, 'responsable@test.com',
  encode(sha256('Test1234!'), 'hex'),
  false
FROM etablissements WHERE email = 'responsable@test.com';
```

Puis connectez-vous sur http://localhost:3000/login avec `responsable@test.com` / `Test1234!`.

### SuperAdmin
Créer un token SuperAdmin directement (pas d'endpoint de login dédié dans la v1) :

```python
# Dans un shell Python sur le backend
from app.core.security import create_access_token
token = create_access_token({"sub": "superadmin", "role": "superadmin"})
print(token)
```

Utilisez ce token en header `Authorization: Bearer <token>` pour accéder à `/admin/*`.

---

## Structure des routes API

### Diagnostic (public)
| Méthode | Route | Description |
|---|---|---|
| `POST` | `/diagnostic/start` | Soumet les symptômes, reçoit les questions de clarification |
| `POST` | `/diagnostic/answer` | Répond aux questions, reçoit le diagnostic et les établissements |

### Authentification (Responsable)
| Méthode | Route | Description |
|---|---|---|
| `POST` | `/auth/login` | Connexion email + mot de passe |
| `POST` | `/auth/change-password` | Changement de mot de passe (requis au 1er login) |

### Établissements (Responsable authentifié)
| Méthode | Route | Description |
|---|---|---|
| `GET` | `/etablissements/me` | Récupère les données de son établissement |
| `PATCH` | `/etablissements/me` | Met à jour nom, adresse, téléphone, horaires |
| `POST` | `/etablissements/me/validate` | Valide l'établissement (le rend visible dans les recherches) |
| `POST` | `/etablissements/me/reject` | Rejette l'établissement |
| `GET` | `/etablissements/me/stats` | Statistiques de recommandations |

### Administration (SuperAdmin)
| Méthode | Route | Description |
|---|---|---|
| `GET` | `/admin/stats` | Statistiques globales de la plateforme |
| `GET` | `/admin/requetes` | Liste des requêtes avec filtres (date, zone, type) |
| `GET` | `/admin/export/csv` | Export CSV des requêtes filtrées |
| `GET` | `/admin/export/pdf` | Export PDF du rapport |

### Webhook
| Méthode | Route | Description |
|---|---|---|
| `POST` | `/webhook/kobo` | Réception des données KoboToolbox |

---

## Tests

### Tests backend (Python)

```bash
# Depuis le répertoire backend/
cd backend
pip install -r requirements.txt

# Lancer tous les tests
pytest

# Tests de propriétés uniquement (Hypothesis)
pytest tests/properties/ -v

# Tests unitaires uniquement
pytest tests/unit/ -v

# Avec couverture de code
pytest --cov=app --cov-report=term-missing
```

### Tests frontend (TypeScript)

```bash
cd frontend
npm install
npm test
```

---

## Variables d'environnement

Toutes les variables sont dans `.env` (copié depuis `.env.example`).

| Variable | Obligatoire | Défaut | Description |
|---|---|---|---|
| `POSTGRES_DB` | Oui | `ruben_db` | Nom de la base PostgreSQL |
| `POSTGRES_USER` | Oui | `ruben_user` | Utilisateur PostgreSQL |
| `POSTGRES_PASSWORD` | Oui | `ruben_pass` | Mot de passe PostgreSQL |
| `DATABASE_URL` | Oui | — | URL SQLAlchemy async complète |
| `OLLAMA_BASE_URL` | Oui | `http://host.docker.internal:11434` | Adresse de l'API Ollama |
| `JWT_SECRET` | **Oui** | *(à changer)* | Clé de signature JWT (min. 32 caractères aléatoires) |
| `JWT_EXPIRY_MINUTES` | Non | `60` | Durée de vie des tokens JWT en minutes |
| `MAX_LOGIN_ATTEMPTS` | Non | `5` | Seuil anti-brute-force avant verrouillage |
| `KOBO_WEBHOOK_SECRET` | Oui | *(à changer)* | Secret partagé avec KoboToolbox |

> **Sécurité** : Ne commitez jamais le fichier `.env`. Il est déjà dans `.gitignore`.

---

## Notes spécifiques par OS

### Linux
`host.docker.internal` est résolu via `extra_hosts: host.docker.internal:host-gateway` dans le `docker-compose.yml`. Aucune configuration supplémentaire nécessaire.

### macOS / Windows
`host.docker.internal` est résolu automatiquement par Docker Desktop.

### Ollama sur Linux sans systemd
Si Ollama n'est pas lancé automatiquement au démarrage :
```bash
ollama serve &
```

---

## Arrêter et nettoyer

```bash
# Arrêter les services
docker compose down

# Arrêter ET supprimer les données (volume PostgreSQL)
docker compose down -v

# Reconstruire les images après modification du code
docker compose up --build
```

---

## Dépannage

| Problème | Solution |
|---|---|
| `Connection refused` à Ollama | Vérifiez que `ollama serve` tourne sur le port 11434 |
| Le pipeline Kaggle échoue au démarrage | Ollama n'est pas encore prêt — le conteneur redémarre automatiquement (`restart: on-failure`) |
| Aucun résultat RAG (seuil 0.7 non atteint) | Dataset insuffisant ou symptômes trop vagues — vérifiez que le pipeline a bien ingéré des données |
| `JWT_SECRET` manquant | Copiez `.env.example` en `.env` et renseignez `JWT_SECRET` |
| Port 5432 déjà utilisé | Modifiez `ports: "5432:5432"` dans `docker-compose.yml` ou arrêtez le PostgreSQL local |
| Hot reload frontend ne fonctionne pas | Vérifiez que le volume `./frontend/src:/app/src` est bien monté |

---

## Licence

Projet académique — RUBEN © 2025
