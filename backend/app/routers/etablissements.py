from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.compte_ets import CompteEts
from app.models.etablissement import Etablissement, EtablissementService, Service
from app.models.medical_knowledge import MedicalKnowledge
from app.schemas.etablissement import EtablissementDetail, EtablissementUpdate, EtablissementStats, ServiceDetail
from app.services.ollama_client import ollama_client
from app.services.stats import get_etablissement_stats
from datetime import datetime, timezone

log = logging.getLogger(__name__)

router = APIRouter(prefix="/etablissements", tags=["etablissements"])


async def _get_etablissement(compte: CompteEts, db: AsyncSession) -> Etablissement:
    result = await db.execute(select(Etablissement).where(Etablissement.id == compte.etablissement_id))
    ets = result.scalar_one_or_none()
    if not ets:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Établissement introuvable")
    return ets


async def _build_detail(ets: Etablissement, db: AsyncSession) -> EtablissementDetail:
    from sqlalchemy import text
    coords = await db.execute(
        text("SELECT ST_Y(localisation::geometry) AS lat, ST_X(localisation::geometry) AS lon "
             "FROM etablissements WHERE id = :eid"),
        {"eid": str(ets.id)},
    )
    coord = coords.first()
    lat = float(coord.lat) if coord else 0.0
    lon = float(coord.lon) if coord else 0.0

    svc_res = await db.execute(
        select(EtablissementService, Service)
        .join(Service, Service.id == EtablissementService.service_id)
        .where(EtablissementService.etablissement_id == ets.id)
    )
    services = [
        ServiceDetail(id=es.id, nom=svc.nom, disponible=es.disponible)
        for es, svc in svc_res.fetchall()
    ]

    return EtablissementDetail(
        id=ets.id,
        nom=ets.nom,
        type=ets.type,
        adresse=ets.adresse,
        latitude=lat,
        longitude=lon,
        telephone=ets.telephone,
        services=services,
        horaires=ets.horaires or {},
        statut=ets.statut,
    )


@router.get("/me", response_model=EtablissementDetail)
async def get_my_etablissement(
    compte: CompteEts = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ets = await _get_etablissement(compte, db)
    return await _build_detail(ets, db)


@router.patch("/me", response_model=EtablissementDetail)
async def update_my_etablissement(
    update: EtablissementUpdate,
    compte: CompteEts = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ets = await _get_etablissement(compte, db)
    if update.nom is not None:
        ets.nom = update.nom
    if update.adresse is not None:
        ets.adresse = update.adresse
    if update.telephone is not None:
        ets.telephone = update.telephone
    if update.horaires is not None:
        ets.horaires = update.horaires
    # statut is NOT touched (Property 27)
    await db.commit()
    await db.refresh(ets)
    return await _build_detail(ets, db)


@router.post("/me/validate")
async def validate_etablissement(
    compte: CompteEts = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ets = await _get_etablissement(compte, db)
    ets.statut = "valide"
    ets.validated_at = datetime.now(timezone.utc)
    await db.commit()

    # Ingest into medical_knowledge
    try:
        content = (
            f"ÉTABLISSEMENT : {ets.nom}. "
            f"TYPE : {ets.type}. "
            f"ADRESSE : {ets.adresse}. "
        )
        embedding = await ollama_client.embed(content)
        vector_str = "[" + ",".join(str(x) for x in embedding) + "]"

        from sqlalchemy import text
        await db.execute(text("""
            INSERT INTO medical_knowledge (id, content, embedding, metadata, source)
            VALUES (gen_random_uuid(), :content, :emb::vector, :meta::jsonb, 'etablissement')
            ON CONFLICT DO NOTHING
        """), {
            "content": content,
            "emb": vector_str,
            "meta": __import__("json").dumps({"etablissement_id": str(ets.id), "nom": ets.nom}),
        })
        await db.commit()
    except Exception as exc:
        log.warning("RAG ingestion failed for etablissement %s: %s", ets.id, exc)

    return {"message": "Établissement validé avec succès"}


@router.post("/me/reject")
async def reject_etablissement(
    compte: CompteEts = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ets = await _get_etablissement(compte, db)
    ets.statut = "refuse"
    await db.commit()
    return {"message": "Établissement rejeté"}


@router.get("/me/stats", response_model=EtablissementStats)
async def get_my_stats(
    compte: CompteEts = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_etablissement_stats(str(compte.etablissement_id), db)
