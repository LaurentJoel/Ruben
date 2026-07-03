"""
Adaptateur SQL du pipeline d'alimentation de la base RAG (implémente ports.DatasetRepo).

Toute la connaissance du schéma (datasets_medicaux, medical_knowledge_staging,
versions_base_connaissance, medical_knowledge) est confinée ici ; le service
d'ingestion et le routeur n'en dépendent qu'à travers le port.
"""

from __future__ import annotations

import json

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


def _dataset_dict(r) -> dict:
    return {
        "id": str(r.id),
        "nom_fichier": r.nom_fichier,
        "langue": r.langue,
        "statut": r.statut,
        "rapport_qualite": r.rapport_qualite or None,
        "uploaded_at": r.uploaded_at.isoformat(),
        # statut de la version issue de ce dataset (production / archive), sinon None
        "version_statut": r.version_statut,
    }


_SELECT_DATASETS = (
    "SELECT d.id, d.nom_fichier, d.langue, d.statut, d.rapport_qualite, d.uploaded_at, "
    "       v.statut AS version_statut "
    "FROM datasets_medicaux d "
    "LEFT JOIN versions_base_connaissance v ON v.dataset_id = d.id "
)


class DatasetRepository:
    def __init__(self, db: AsyncSession):
        self._db = db

    async def create_dataset(self, nom_fichier: str, langue: str, uploaded_by: str | None) -> str:
        row = (await self._db.execute(text(
            "INSERT INTO datasets_medicaux (nom_fichier, langue, statut, uploaded_by) "
            "VALUES (:n, :l, 'en_traitement', :u) RETURNING id"),
            {"n": nom_fichier, "l": langue, "u": uploaded_by},
        )).first()
        await self._db.commit()
        return str(row.id)

    async def set_statut(self, dataset_id: str, statut: str, rapport: dict | None = None) -> None:
        await self._db.execute(text(
            "UPDATE datasets_medicaux "
            "SET statut = :s::statut_dataset, "
            "    rapport_qualite = COALESCE(:r::jsonb, rapport_qualite) "
            "WHERE id = :id"),
            {"s": statut, "r": json.dumps(rapport) if rapport is not None else None, "id": dataset_id},
        )
        await self._db.commit()

    async def add_staging_rows(self, dataset_id: str, rows: list[dict]) -> None:
        for r in rows:
            vec = "[" + ",".join(str(x) for x in r["embedding"]) + "]"
            await self._db.execute(text(
                "INSERT INTO medical_knowledge_staging (contenu, embedding, metadata, dataset_id) "
                "VALUES (:c, :e::vector, :m::jsonb, :d)"),
                {"c": r["contenu"], "e": vec, "m": json.dumps(r["metadata"]), "d": dataset_id},
            )
        await self._db.commit()

    async def clear_staging(self, dataset_id: str) -> None:
        await self._db.execute(
            text("DELETE FROM medical_knowledge_staging WHERE dataset_id = :d"), {"d": dataset_id})
        await self._db.commit()

    async def get_dataset(self, dataset_id: str) -> dict | None:
        r = (await self._db.execute(
            text(_SELECT_DATASETS + "WHERE d.id = :id"), {"id": dataset_id})).first()
        return _dataset_dict(r) if r else None

    async def list_datasets(self) -> list[dict]:
        rows = (await self._db.execute(
            text(_SELECT_DATASETS + "ORDER BY d.uploaded_at DESC"))).fetchall()
        return [_dataset_dict(r) for r in rows]

    async def promote_dataset(self, dataset_id: str) -> dict:
        """Publie le staging d'un dataset comme nouvelle version de production.

        Transaction : archive la version courante, crée la nouvelle version
        'production', copie le staging dans medical_knowledge, purge le staging.
        Lève ValueError si le dataset n'est pas dans un état publiable.
        """
        ds = (await self._db.execute(
            text("SELECT statut FROM datasets_medicaux WHERE id = :id"), {"id": dataset_id})).first()
        if ds is None:
            raise ValueError("Dataset introuvable")
        if ds.statut != "en_attente_validation":
            raise ValueError("Ce dataset n'est pas en attente de validation")
        already = (await self._db.execute(text(
            "SELECT COUNT(*) FROM versions_base_connaissance WHERE dataset_id = :d"),
            {"d": dataset_id})).scalar() or 0
        if already:
            raise ValueError("Ce dataset a déjà été publié")
        n = (await self._db.execute(text(
            "SELECT COUNT(*) FROM medical_knowledge_staging WHERE dataset_id = :d"),
            {"d": dataset_id})).scalar() or 0
        if n == 0:
            raise ValueError("Aucune donnée en staging à publier")

        await self._db.execute(
            text("UPDATE versions_base_connaissance SET statut = 'archive' WHERE statut = 'production'"))
        version_id = (await self._db.execute(text(
            "INSERT INTO versions_base_connaissance (dataset_id, langue, statut, rapport_qualite) "
            "SELECT id, langue, 'production', rapport_qualite FROM datasets_medicaux WHERE id = :d "
            "RETURNING id"),
            {"d": dataset_id})).scalar()
        await self._db.execute(text(
            "INSERT INTO medical_knowledge (contenu, embedding, metadata, version_id) "
            "SELECT contenu, embedding, metadata, :v "
            "FROM medical_knowledge_staging WHERE dataset_id = :d"),
            {"v": version_id, "d": dataset_id})
        await self._db.execute(
            text("DELETE FROM medical_knowledge_staging WHERE dataset_id = :d"), {"d": dataset_id})
        await self._db.commit()
        return {"version_id": str(version_id), "documents": int(n)}

    async def production_version(self) -> dict | None:
        r = (await self._db.execute(text(
            "SELECT v.id, v.langue, v.created_at, "
            "  (SELECT COUNT(*) FROM medical_knowledge k WHERE k.version_id = v.id) AS documents "
            "FROM versions_base_connaissance v "
            "WHERE v.statut = 'production' ORDER BY v.created_at DESC LIMIT 1"))).first()
        if r is not None:
            return {"version_id": str(r.id), "langue": r.langue,
                    "created_at": r.created_at.isoformat(), "documents": int(r.documents)}
        # Repli : connaissance héritée sans version (version_id NULL).
        total = (await self._db.execute(text("SELECT COUNT(*) FROM medical_knowledge"))).scalar() or 0
        if total:
            return {"version_id": None, "langue": None, "created_at": None, "documents": int(total)}
        return None
