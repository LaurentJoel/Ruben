# RUBEN — Cloud-First Edition

Plateforme conversationnelle d'orientation médicale pour le Cameroun. L'utilisateur décrit
ses symptômes en langage naturel ; RUBEN classe l'intention, raisonne sur une base de
connaissance médicale, et oriente vers la bonne spécialité et l'établissement le plus proche —
ou trouve un médicament, un établissement ou un service.

**Architecture 100 % Docker, zéro modèle lourd en local.** Toute l'IA est externalisée sur des
API cloud à tier gratuit (OpenRouter, Gemini, Hugging Face, Google Translate). Pensée pour un
poste de développement léger (Mac Intel, etc.).

> **L'application démarre et fonctionne SANS aucune clé API.** En l'absence de clés, chaque
> client cloud bascule sur une heuristique déterministe locale (classification par mots-clés,
> pseudo-embeddings, pas de traduction). Renseignez les clés pour activer la vraie intelligence.

---

## Sommaire

- [Ce que fait RUBEN](#ce-que-fait-ruben)
- [Architecture](#architecture)
- [Démarrage rapide](#démarrage-rapide)
- [Clés API (optionnelles)](#clés-api-optionnelles)
- [Comptes de démonstration](#comptes-de-démonstration)
- [Design](#design)
- [Sécurité](#sécurité)
- [Structure du projet](#structure-du-projet)

---

## Ce que fait RUBEN

| Rôle | Accès | Capacités |
|------|-------|-----------|
| **Utilisateur** | Ouvre l'app (prénom + âge + arrondissement, sans mot de passe) | Chat : diagnostic, recherche de médicament, d'établissement, de service. Discussions & archives (10 actives max, rotation automatique). |
| **Responsable établissement** | `Ctrl`+`5` puis email/mot de passe | Valide ses infos, gère ses stocks, consulte ses KPIs de recommandation. |
| **Super Admin** | `Ctrl`+`5` puis email/mot de passe | Supervision nationale, suivi des établissements, surveillance épidémiologique (seuil configurable), refus pour fraude. |

Le message de l'utilisateur est routé vers **4 branches d'intention** : `diagnostic`,
`medicament`, `etablissement`, `service`. Si l'intention est ambiguë, RUBEN demande
explicitement (4 boutons) plutôt que de deviner.

---

## Architecture

```
┌──────────────────────────── Docker ────────────────────────────┐
│                                                                 │
│   frontend (React/Vite :3000) ──► backend (FastAPI :8000) ──►   │
│                                        │        postgres :5432  │
│                                        │      (PostGIS+pgvector) │
│                                        ▼                         │
│        OpenRouter · Gemini · Hugging Face · Google Translate    │
│                    (API cloud, tier gratuit)                    │
└─────────────────────────────────────────────────────────────────┘
```

- **Classification d'intention + génération** → OpenRouter (`mistral-7b-instruct:free`)
- **Embeddings** (768 dim) → Gemini (`text-embedding-004`)
- **Raisonnement médical** → Hugging Face (`BioMistral-7B`), repli sur OpenRouter
- **Traduction** → Google Translate (repli LibreTranslate optionnel)
- **Recherche vectorielle & géospatiale** → pgvector + PostGIS dans un seul conteneur Postgres

La traduction n'intervient **qu'après** la classification et **uniquement** pour les branches à
texte libre (diagnostic, médicament) — les branches structurées (établissement, service)
n'appellent jamais l'API de traduction.

---

## Démarrage rapide

### Prérequis
- Docker + Docker Compose (v2)

### Lancement

```bash
cd ruben-cloud
cp .env.example .env      # fonctionne tel quel, même sans clés API
docker compose up --build
```

Au premier démarrage :
1. L'image Postgres custom se construit (PostGIS + pgvector + pg_trgm).
2. Le schéma et les données de démo sont chargés (`db/init/`).
3. Le backend amorce automatiquement la base de connaissance médicale (corpus FR intégré).

### Accès

| Interface | URL |
|-----------|-----|
| Application | http://localhost:3000 |
| API (Swagger) | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |

Essayez : *« j'ai de la fièvre et mal à la tête depuis ce matin »*, puis renseignez l'âge/poids
quand RUBEN les demande.

---

## Clés API (optionnelles)

Renseignez-les dans `.env` pour activer la vraie IA. Chacune est indépendante : vous pouvez
n'en activer qu'une.

| Variable | Où l'obtenir | Rôle |
|----------|--------------|------|
| `OPENROUTER_API_KEY` | https://openrouter.ai/keys | Classification + génération |
| `GEMINI_API_KEY` | https://aistudio.google.com/apikey | Embeddings |
| `HUGGINGFACE_API_TOKEN` | https://huggingface.co/settings/tokens | Raisonnement médical |
| `GOOGLE_TRANSLATE_API_KEY` | Google Cloud Console | Traduction multilingue |

Après modification de `.env` : `docker compose up -d --build backend`.

---

## Comptes de démonstration

Créés automatiquement par `db/init/02_seed.sql` :

| Rôle | Email | Mot de passe |
|------|-------|--------------|
| Super Admin | `admin@sante.gov.cm` | `ruben-admin-2026` |
| Responsable (hôpital) | `central@ruben.cm` | `ruben2025` |
| Responsable (pharmacie) | `pharmacentre@ruben.cm` | `ruben2025` |

Connexion via `Ctrl`+`5` sur la page d'accueil.

> Les mots de passe par défaut déclenchent l'invitation à changer de mot de passe côté responsable.
> Changez-les avant tout usage réel.

---

## Design

Identité visuelle **« Calm clinic, warm data »** — pensée pour un contexte de santé anxiogène :
rassurer sans être clinique.

- **Palette** : pin profond `#0E3B31`, vert soin `#2FA37C`, or camerounais `#F0B24A`, papier chaud `#F4EFE6`.
- **Typographie** : Bricolage Grotesque (titres) · Figtree (texte) · JetBrains Mono (données).
- **Élément signature** : le *reasoning stepper* — le pipeline cloud invisible (comprendre →
  chercher → orienter) devient un fil d'étapes calme et lisible qui rassure pendant l'attente,
  puis se résout en une carte d'orientation avec pulsation de sévérité.

Accessibilité : focus clavier visible, `prefers-reduced-motion` respecté, responsive mobile.

### Système de composants (stack 21st.dev)

L'UI premium s'appuie sur la même stack que les composants 21st.dev, intégrée à la palette RUBEN :

- **Tailwind CSS** — configuré avec `preflight` désactivé : la couche utilitaire est purement
  additive et ne réinitialise pas le CSS hand-written existant (`tokens.css` / `global.css`).
- **shadcn/ui-style primitives** — `Button` (variantes CVA + effet *shine*) et `Card` dans
  `src/components/ui/`, avec le helper `cn()` (clsx + tailwind-merge).
- **Framer Motion** — motion helpers respectant `prefers-reduced-motion` :
  - `AuroraBackground` — nappes de couleur qui dérivent derrière le hero
  - `ShimmerText` — dégradé animé sur l'accent du titre
  - `Stagger` / `FadeIn` — révélations échelonnées
  - `AnimatedNumber` — compteurs qui s'incrémentent sur les KPIs
  - entrées *spring* sur la carte d'orientation et la modale de connexion

> Note : les composants ne sont pas copiés depuis le catalogue 21st.dev (service externe non
> connecté ici) — ils sont reconstruits sur la même fondation (Tailwind + shadcn + Motion) et
> teintés à l'identité RUBEN, ce qui évite l'aspect « template » générique.

---

## Sécurité

- Aucune donnée de santé nominative : l'utilisateur ne fournit ni nom de famille, ni email, ni téléphone.
- Mots de passe hachés (SHA-256), jamais stockés en clair.
- JWT signé, expiration configurable ; endpoints pro protégés par rôle (`ets` / `super_admin`).
- Requêtes SQL entièrement paramétrées (anti-injection).
- Erreurs d'auth génériques (ne révèlent pas si c'est l'email ou le mot de passe qui est faux).
- Webhook Kobo validé (Pydantic) ; payload invalide → HTTP 400.
- `.env` ignoré par Git ; aucune clé committée.
- Dégradation gracieuse : une panne cloud n'expose jamais de trace interne à l'utilisateur.

---

## Structure du projet

```
ruben-cloud/
├── docker-compose.yml
├── .env.example
├── db/
│   ├── Dockerfile              # Postgres 15 + PostGIS + pgvector + pg_trgm
│   └── init/                   # 01_init.sql (schéma) · 02_seed.sql (démo)
├── backend/
│   └── app/
│       ├── core/               # config, db, security, dependencies
│       ├── schemas/            # modèles Pydantic
│       ├── services/           # cloud_clients, knowledge (RAG), geo, branches
│       └── routers/            # session, discussions, chat, auth, webhook, ets, admin
└── frontend/
    └── src/
        ├── styles/             # tokens.css, global.css, chat.css, dashboard.css
        ├── components/         # chat/, ui/
        ├── pages/              # Onboarding, ChatPage, LoginModal, EtsDashboard, AdminDashboard
        ├── hooks/              # useSession, useGeolocation
        └── api/                # client axios + endpoints
```

---

## Notes

- Ceci est un outil d'**orientation**, jamais un diagnostic médical définitif. Chaque réponse le rappelle.
- Le corpus médical intégré est volontairement restreint (démo). Le Super Admin peut, dans une
  version étendue, verser des datasets via un pipeline versionné avec staging (voir la spécification).
