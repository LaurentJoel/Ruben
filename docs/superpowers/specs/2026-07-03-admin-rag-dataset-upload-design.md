# Admin RAG Dataset Upload — Design

**Date:** 2026-07-03
**Branch:** `cloud`
**Status:** Approved

## Goal

Give the Super Admin (Ministère de la Santé) a way, from the admin dashboard, to
upload a medical dataset that feeds the RAG knowledge base — respecting the
project's loose-coupling (ports & adapters) architecture and the existing
dashboard aesthetic.

## Context

The RAG component is `medical_knowledge` (pgvector), searched by
`app/services/knowledge.py::rag_search`. The DB schema already scaffolds this
feature:

- `medical_knowledge.version_id UUID`
- `medical_knowledge_staging (contenu, embedding, metadata, dataset_id)`
- `datasets_medicaux (nom_fichier, langue, statut, rapport_qualite, uploaded_by, uploaded_at)`
- `versions_base_connaissance (dataset_id, langue, statut, rapport_qualite, created_at)`
- `statut_dataset ENUM('en_traitement','en_attente_validation','rejete','erreur_parsing','erreur_embedding')`
- `statut_version ENUM('brouillon','production','archive')`

Embeddings go through the `Embedder` port (Gemini, with a deterministic local
fallback), so ingestion never hard-depends on a cloud key.

## Scope (approved)

- **Full pipeline**: upload → parse → embed into staging → quality report →
  admin validates → promote to a new production version.
- **Format**: JSONL, one object per line `{"contenu": "...", "metadata": {...}}`
  — mirrors `SEED_CORPUS`.
- **Processing**: async FastAPI `BackgroundTask`; the upload returns immediately
  with `statut='en_traitement'`; the dashboard polls.

## Architecture — loose coupling

RAG ingestion is domain logic, so it goes through the ports/services layer (like
`ChatService`), not raw SQL in the router. Existing admin endpoints (inline SQL)
are left untouched; we do not refactor unrelated code.

New / changed pieces:

| File | Role |
|------|------|
| `app/services/ports.py` | New `DatasetRepo` Protocol; extend `KnowledgeRepo` with `production_version_id()` + `promote_dataset()` |
| `app/services/dataset_ingestion.py` | Pure domain logic: parse JSONL, validate rows, build quality report, embed via `Embedder`, hand rows to repo. No FastAPI, no SQL. |
| `app/repositories/dataset_repo.py` | `DatasetRepository` — all SQL for datasets/staging/versions/promotion |
| `app/repositories/knowledge_repo.py` | Add `production_version_id`, `promote_dataset`; make `search` version-aware |
| `app/services/knowledge.py` | `rag_search` filters to production version (fallback = all rows); seed becomes an initial production version |
| `app/core/providers.py` | Wire `DatasetRepository` + ingestion service (composition root) |
| `app/routers/admin.py` | Thin endpoints depending on the service via `Depends` |
| `app/schemas/models.py` | Response models for dataset list / detail |

## Data flow

```
POST /admin/datasets  (multipart .jsonl, field "file", optional "langue")
  → DatasetRepository.create_dataset(nom, langue, admin_id) → statut 'en_traitement'
  → return {id, statut} immediately
  → BackgroundTask ingest(dataset_id, raw_bytes):
       parse+validate JSONL  → rows[], rejets[]
       embed each valid row (Embedder) → staging (dataset_id)
       rapport_qualite = {total, valides, rejetes, erreurs[]}
       statut → 'en_attente_validation'
       on parse error   → 'erreur_parsing'
       on embed failure  → 'erreur_embedding'
GET  /admin/datasets              → list {id, nom, langue, statut, rapport_qualite, uploaded_at}
GET  /admin/knowledge/version     → current production version summary + doc count
POST /admin/datasets/{id}/valider → new versions_base_connaissance 'production',
                                     copy staging → medical_knowledge (version_id),
                                     archive previous production version,
                                     clear staging, statut stays 'en_attente_validation'→(consumed)
POST /admin/datasets/{id}/rejeter → statut 'rejete', delete its staging rows
```

## Versioning ↔ search coupling (key detail)

`rag_search` currently scans **all** of `medical_knowledge`. With versions it
must scan only the **production** version:

- `ensure_seed_knowledge` creates an initial `'production'` version and tags the
  seed rows with its `version_id`. There is therefore always exactly one
  production version in a fresh install.
- `rag_search` resolves the current production `version_id` and filters to it.
  **If no production version exists, it falls back to scanning all rows** — this
  keeps any legacy `version_id IS NULL` data searchable.
- Promotion flips the previous production version to `'archive'` and the new one
  to `'production'` in one transaction, so search switches atomically with no
  downtime.

## Frontend (matches existing aesthetic)

New **"Base de connaissance (RAG)"** section in `AdminDashboard.tsx`, reusing
`dash-card`, `dash-table`, `dash-status`, `dash-chip` and the
`--pine-800`/`--amber-500` tokens:

- Upload zone (`.jsonl` only) styled with the pine/amber palette.
- Datasets table: filename, date, status pill, quality summary
  (`142 valides · 3 rejetés`), and **Valider / Rejeter** actions on
  `en_attente_validation` rows.
- "Version en production" indicator (doc count).
- Polls `GET /admin/datasets` every ~4s while any dataset is `en_traitement`.
- `api/index.ts`: extend the `admin` object with `datasets`, `uploadDataset`,
  `datasetReport`, `validateDataset`, `rejectDataset`, `knowledgeVersion`.

New CSS lives in `styles/dashboard.css` reusing existing tokens
(`dash-upload`, `dash-upload-zone`, small additions only).

## Error handling

- Row-level validation (missing/empty `contenu`, non-object `metadata`) is
  collected into `rapport_qualite.erreurs[]`; a bad row never aborts the batch.
- Empty file or zero valid rows → `statut='erreur_parsing'` with an explanatory
  report.
- Embedding failure of a batch → `statut='erreur_embedding'`.
- Upload guarded by `require_admin`; `.jsonl` extension + size cap
  (`MAX_DATASET_BYTES`, default 10 MB) enforced before the background task.

## Testing

- Unit tests for `dataset_ingestion` with a fake `Embedder` and a fake
  `DatasetRepo`:
  - valid JSONL → all rows staged, report counts correct
  - mixed valid/invalid rows → invalids in report, valids staged
  - empty / non-JSON file → `erreur_parsing`
  - embedder raises → `erreur_embedding`
- Keeps the RAG ingestion independently verifiable without a DB or cloud key.

## Out of scope (YAGNI)

- CSV / JSON-array formats (JSONL only for now).
- Per-row re-embedding / incremental updates.
- Rollback UI to a previous archived version (data model supports it; no UI yet).
