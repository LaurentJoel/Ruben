"""Dashboard Super Admin (Ministère de la Santé)."""

from __future__ import annotations

import logging

from fastapi import (
    APIRouter, Body, Depends, BackgroundTasks, UploadFile, File, Form, HTTPException,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db, AsyncSessionLocal
from app.core.dependencies import require_admin
from app.core.providers import get_dataset_repo
from app.repositories.dataset_repo import DatasetRepository
from app.services import dataset_ingestion
from app.services.cloud_clients import embedding_client

log = logging.getLogger("ruben.admin")

router = APIRouter(prefix="/admin", tags=["admin"])


# ============================================================
# Base de connaissance (RAG) — alimentation par dataset
# ============================================================
async def _process_dataset(dataset_id: str, raw: bytes) -> None:
    """Tâche de fond : parse + vectorise le dataset vers le staging.

    Ouvre sa propre session : la session de la requête est déjà fermée quand la
    tâche de fond s'exécute.
    """
    try:
        async with AsyncSessionLocal() as db:
            await dataset_ingestion.ingest(dataset_id, raw, DatasetRepository(db), embedding_client)
    except Exception as exc:  # noqa: BLE001
        log.exception("Échec du traitement du dataset %s", dataset_id)
        try:
            async with AsyncSessionLocal() as db:
                await DatasetRepository(db).set_statut(
                    dataset_id, "erreur_embedding", {"message": f"Erreur interne : {exc}"})
        except Exception:  # noqa: BLE001
            pass


@router.post("/datasets")
async def upload_dataset(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    langue: str = Form("fr"),
    admin=Depends(require_admin),
    repo: DatasetRepository = Depends(get_dataset_repo),
):
    if not file.filename or not file.filename.lower().endswith(".jsonl"):
        raise HTTPException(400, "Format attendu : un fichier .jsonl")
    raw = await file.read()
    if not raw:
        raise HTTPException(400, "Fichier vide")
    if len(raw) > settings.MAX_DATASET_BYTES:
        limite = settings.MAX_DATASET_BYTES // (1024 * 1024)
        raise HTTPException(413, f"Fichier trop volumineux (max {limite} Mo)")
    dataset_id = await repo.create_dataset(file.filename, langue, admin.get("sub"))
    background.add_task(_process_dataset, dataset_id, raw)
    return {"id": dataset_id, "statut": "en_traitement"}


@router.get("/datasets")
async def list_datasets(_admin=Depends(require_admin),
                        repo: DatasetRepository = Depends(get_dataset_repo)):
    return await repo.list_datasets()


@router.post("/datasets/{dataset_id}/valider")
async def valider_dataset(dataset_id: str, _admin=Depends(require_admin),
                          repo: DatasetRepository = Depends(get_dataset_repo)):
    try:
        result = await repo.promote_dataset(dataset_id)
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    return {"message": "Version publiée en production", **result}


@router.post("/datasets/{dataset_id}/rejeter")
async def rejeter_dataset(dataset_id: str, _admin=Depends(require_admin),
                          repo: DatasetRepository = Depends(get_dataset_repo)):
    if await repo.get_dataset(dataset_id) is None:
        raise HTTPException(404, "Dataset introuvable")
    await repo.clear_staging(dataset_id)
    await repo.set_statut(dataset_id, "rejete")
    return {"message": "Dataset rejeté", "statut": "rejete"}


@router.get("/knowledge/version")
async def knowledge_version(_admin=Depends(require_admin),
                            repo: DatasetRepository = Depends(get_dataset_repo)):
    return await repo.production_version()


@router.get("/overview")
async def overview(_admin=Depends(require_admin), db: AsyncSession = Depends(get_db)):
    stat = (await db.execute(text("""
        SELECT
          COUNT(*) FILTER (WHERE statut_etablissement = 'en_attente') AS attente,
          COUNT(*) FILTER (WHERE statut_etablissement = 'valide')     AS valide,
          COUNT(*) FILTER (WHERE statut_etablissement = 'refuse')     AS refuse
        FROM etablissements
    """))).first()
    users = (await db.execute(text("SELECT COUNT(*) FROM users"))).scalar() or 0
    diag = (await db.execute(
        text("SELECT COUNT(*) FROM requetes WHERE intention = 'diagnostic'")
    )).scalar() or 0
    return {
        "etablissements": {"en_attente": stat.attente, "valide": stat.valide, "refuse": stat.refuse},
        "utilisateurs": users,
        "requetes_diagnostic": diag,
    }


@router.get("/etablissements")
async def list_ets(statut: str | None = None, _admin=Depends(require_admin),
                   db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(text("""
        SELECT id, nom, type_etablissement, email, arrondissement, statut_etablissement,
               created_at, updated_at
        FROM etablissements
        WHERE (:statut IS NULL OR statut_etablissement = :statut)
        ORDER BY updated_at DESC
    """), {"statut": statut})).fetchall()
    return [{
        "id": str(r.id), "nom": r.nom, "type": r.type_etablissement, "email": r.email,
        "arrondissement": r.arrondissement, "statut": r.statut_etablissement,
        "created_at": r.created_at.isoformat(), "updated_at": r.updated_at.isoformat(),
    } for r in rows]


@router.post("/etablissements/{ets_id}/refuse")
async def refuse(ets_id: str, motif: str = Body(..., embed=True),
                 _admin=Depends(require_admin), db: AsyncSession = Depends(get_db)):
    await db.execute(
        text("UPDATE etablissements SET statut_etablissement = 'refuse', motif_refus = :m WHERE id = :id"),
        {"m": motif, "id": ets_id},
    )
    await db.commit()
    return {"message": "Établissement refusé", "statut": "refuse"}


@router.get("/surveillance")
async def surveillance(_admin=Depends(require_admin), db: AsyncSession = Depends(get_db)):
    seuil = int((await db.execute(
        text("SELECT valeur FROM parametres_systeme WHERE cle = 'epidemic_alert_threshold'")
    )).scalar() or 25)

    pics = (await db.execute(text("""
        SELECT u.arrondissement AS zone, COUNT(*) AS nb
        FROM requetes r
        JOIN discussions d ON d.id = r.discussion_id
        JOIN users u ON u.id = d.user_id
        WHERE r.intention = 'diagnostic' AND r.created_at >= now() - interval '1 day'
        GROUP BY u.arrondissement
        HAVING COUNT(*) >= :seuil
        ORDER BY nb DESC
    """), {"seuil": seuil})).fetchall()

    croise = (await db.execute(text("""
        SELECT tranche_age::text AS tranche, specialite_recommandee AS specialite, COUNT(*) AS nb
        FROM requetes
        WHERE tranche_age IS NOT NULL AND specialite_recommandee IS NOT NULL
        GROUP BY tranche_age, specialite_recommandee ORDER BY nb DESC LIMIT 20
    """))).fetchall()

    sous_desservies = (await db.execute(text("""
        SELECT u.arrondissement AS zone, COUNT(*) AS nb
        FROM requetes r
        JOIN discussions d ON d.id = r.discussion_id
        JOIN users u ON u.id = d.user_id
        WHERE r.intention IN ('diagnostic', 'service') AND r.etablissement_recommande_id IS NULL
        GROUP BY u.arrondissement ORDER BY nb DESC LIMIT 10
    """))).fetchall()

    return {
        "seuil_alerte": seuil,
        "pics_symptomes": [{"zone": r.zone, "nb_requetes": r.nb} for r in pics],
        "tranche_x_specialite": [
            {"tranche": r.tranche, "specialite": r.specialite, "nb": r.nb} for r in croise
        ],
        "zones_sous_desservies": [{"zone": r.zone, "nb": r.nb} for r in sous_desservies],
    }


@router.put("/parametres/seuil")
async def set_seuil(valeur: int = Body(..., embed=True), _admin=Depends(require_admin),
                    db: AsyncSession = Depends(get_db)):
    await db.execute(
        text("UPDATE parametres_systeme SET valeur = :v WHERE cle = 'epidemic_alert_threshold'"),
        {"v": str(valeur)},
    )
    await db.commit()
    return {"seuil_alerte": valeur}
