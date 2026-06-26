from __future__ import annotations

import secrets
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from geoalchemy2.functions import ST_MakePoint, ST_SetSRID

from app.core.database import get_db
from app.core.security import hash_password
from app.models.etablissement import Etablissement
from app.models.compte_ets import CompteEts
from app.schemas.webhook import KoboWebhookPayload

log = logging.getLogger(__name__)

router = APIRouter(prefix="/webhook", tags=["webhook"])


@router.post("/kobo")
async def kobo_webhook(payload: KoboWebhookPayload, db: AsyncSession = Depends(get_db)):
    point = ST_SetSRID(ST_MakePoint(payload.longitude, payload.latitude), 4326)

    result = await db.execute(select(Etablissement).where(Etablissement.email == payload.email))
    ets = result.scalar_one_or_none()

    if ets is None:
        # Create new etablissement + compte
        ets = Etablissement(
            nom=payload.nom,
            type=payload.type,
            adresse=payload.adresse,
            localisation=point,
            telephone=payload.telephone,
            email=payload.email,
            horaires=payload.horaires,
            statut="en_attente",
        )
        db.add(ets)
        await db.flush()

        raw_password = secrets.token_urlsafe(12)
        compte = CompteEts(
            etablissement_id=ets.id,
            email=payload.email,
            password_hash=hash_password(raw_password),
            must_change_password=True,
        )
        db.add(compte)
        log.info("Nouvel établissement créé : %s (%s)", ets.nom, ets.email)
    else:
        # Update existing etablissement, reset to en_attente
        ets.nom = payload.nom
        ets.type = payload.type
        ets.adresse = payload.adresse
        ets.localisation = point
        ets.telephone = payload.telephone
        ets.horaires = payload.horaires
        ets.statut = "en_attente"
        ets.validated_at = None
        log.info("Établissement mis à jour : %s (%s)", ets.nom, ets.email)

    await db.commit()
    return {"message": "Webhook traité avec succès"}
