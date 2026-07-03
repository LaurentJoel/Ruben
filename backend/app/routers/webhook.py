import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import hash_password
from app.core.config import settings
from app.schemas.models import KoboPayload

log = logging.getLogger("ruben.webhook")

router = APIRouter(prefix="/webhook", tags=["webhook"])


@router.post("/kobo")
async def kobo(payload: KoboPayload, db: AsyncSession = Depends(get_db)):
    try:
        existing = (await db.execute(
            text("SELECT id FROM etablissements WHERE email = :e"), {"e": payload.email}
        )).first()

        point = "ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)"
        params = {
            "nom": payload.nom, "type": payload.type_etablissement, "email": payload.email,
            "tel": payload.telephone, "arr": payload.arrondissement,
            "lon": payload.longitude, "lat": payload.latitude,
            "kobo": payload.kobo_submission_id,
        }

        if existing:
            await db.execute(text(f"""
                UPDATE etablissements SET
                  nom = :nom, type_etablissement = :type, telephone = :tel,
                  arrondissement = :arr, localisation = {point},
                  statut_etablissement = 'en_attente', kobo_submission_id = :kobo
                WHERE email = :email
            """), params)
        else:
            params["pwd"] = hash_password(settings.ETS_DEFAULT_PASSWORD)
            eid = (await db.execute(text(f"""
                INSERT INTO etablissements
                  (nom, type_etablissement, email, telephone, arrondissement, localisation,
                   mot_de_passe_hash, statut_etablissement, kobo_submission_id)
                VALUES
                  (:nom, :type, :email, :tel, :arr, {point}, :pwd, 'en_attente', :kobo)
                RETURNING id
            """), params)).scalar()

            if payload.type_etablissement == "hopital":
                await db.execute(
                    text("INSERT INTO hopitaux_details (etablissement_id, nombre_lits, service_urgences) "
                         "VALUES (:id, :lits, :urg)"),
                    {"id": eid, "lits": payload.nombre_lits, "urg": bool(payload.nombre_lits)},
                )
            elif payload.type_etablissement == "pharmacie":
                await db.execute(
                    text("INSERT INTO pharmacies_details (etablissement_id, garde_permanente) "
                         "VALUES (:id, :g)"),
                    {"id": eid, "g": bool(payload.garde_permanente)},
                )

        await db.commit()
        return {"message": "Établissement enregistré. Statut : en attente de validation."}
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        log.error("Webhook Kobo échec : %s", exc)
        raise HTTPException(400, "Payload webhook invalide ou incomplet")
