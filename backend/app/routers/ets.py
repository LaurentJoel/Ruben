"""Dashboard responsable établissement."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_ets
from app.core.security import hash_password, verify_password

router = APIRouter(prefix="/ets", tags=["ets"])


class EtsUpdate(BaseModel):
    nom: str | None = None
    telephone: str | None = None
    arrondissement: str | None = None


class PasswordChange(BaseModel):
    ancien: str
    nouveau: str


class StockLine(BaseModel):
    nom_medicament: str
    quantite: int
    unite: str = "boîte"
    seuil_bas: int = 10


@router.get("/me")
async def me(auth=Depends(require_ets), db: AsyncSession = Depends(get_db)):
    eid = auth["ets_id"]
    row = (await db.execute(text("""
        SELECT id, nom, type_etablissement, email, telephone, arrondissement,
               statut_etablissement, ST_Y(localisation) AS lat, ST_X(localisation) AS lon
        FROM etablissements WHERE id = :id
    """), {"id": eid})).first()
    if not row:
        raise HTTPException(404, "Établissement introuvable")
    services = (await db.execute(text("""
        SELECT s.nom FROM etablissement_services es JOIN services s ON s.id = es.service_id
        WHERE es.etablissement_id = :id
    """), {"id": eid})).scalars().all()
    return {
        "id": str(row.id), "nom": row.nom, "type": row.type_etablissement,
        "email": row.email, "telephone": row.telephone, "arrondissement": row.arrondissement,
        "statut": row.statut_etablissement, "latitude": row.lat, "longitude": row.lon,
        "services": list(services),
    }


@router.patch("/me")
async def update_me(patch: EtsUpdate, auth=Depends(require_ets), db: AsyncSession = Depends(get_db)):
    eid = auth["ets_id"]
    fields, params = [], {"id": eid}
    for k, v in patch.model_dump(exclude_none=True).items():
        fields.append(f"{k} = :{k}")
        params[k] = v
    if fields:
        # Toute modification d'un établissement validé le repasse en attente (spec B.3.2)
        await db.execute(
            text(f"UPDATE etablissements SET {', '.join(fields)}, statut_etablissement = 'en_attente' "
                 f"WHERE id = :id"),
            params,
        )
        await db.commit()
    return {"message": "Informations mises à jour. Re-validez pour redevenir visible.",
            "statut": "en_attente"}


@router.post("/me/validate")
async def validate(auth=Depends(require_ets), db: AsyncSession = Depends(get_db)):
    await db.execute(
        text("UPDATE etablissements SET statut_etablissement = 'valide' WHERE id = :id"),
        {"id": auth["ets_id"]},
    )
    await db.commit()
    return {"message": "Établissement validé et visible par les utilisateurs.", "statut": "valide"}


@router.post("/me/password")
async def change_password(body: PasswordChange, auth=Depends(require_ets), db: AsyncSession = Depends(get_db)):
    row = (await db.execute(
        text("SELECT mot_de_passe_hash FROM etablissements WHERE id = :id"), {"id": auth["ets_id"]}
    )).first()
    if not row or not verify_password(body.ancien, row.mot_de_passe_hash):
        raise HTTPException(401, "Ancien mot de passe incorrect")
    if len(body.nouveau) < 8:
        raise HTTPException(400, "Le nouveau mot de passe doit contenir au moins 8 caractères")
    await db.execute(
        text("UPDATE etablissements SET mot_de_passe_hash = :h WHERE id = :id"),
        {"h": hash_password(body.nouveau), "id": auth["ets_id"]},
    )
    await db.commit()
    return {"message": "Mot de passe mis à jour"}


@router.get("/me/stocks")
async def get_stocks(auth=Depends(require_ets), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(text("""
        SELECT nom_medicament, quantite, unite, seuil_bas, date_maj
        FROM stocks_medicaments WHERE etablissement_id = :id ORDER BY nom_medicament
    """), {"id": auth["ets_id"]})).fetchall()
    return [{"nom_medicament": r.nom_medicament, "quantite": r.quantite, "unite": r.unite,
             "seuil_bas": r.seuil_bas, "date_maj": r.date_maj.isoformat()} for r in rows]


@router.put("/me/stocks")
async def upsert_stock(line: StockLine, auth=Depends(require_ets), db: AsyncSession = Depends(get_db)):
    await db.execute(text("""
        INSERT INTO stocks_medicaments (etablissement_id, nom_medicament, quantite, unite, seuil_bas, date_maj)
        VALUES (:id, :nom, :q, :u, :s, now())
        ON CONFLICT (etablissement_id, nom_medicament)
        DO UPDATE SET quantite = EXCLUDED.quantite, unite = EXCLUDED.unite,
                      seuil_bas = EXCLUDED.seuil_bas, date_maj = now()
    """), {"id": auth["ets_id"], "nom": line.nom_medicament, "q": line.quantite,
           "u": line.unite, "s": line.seuil_bas})
    await db.commit()
    return {"message": "Stock mis à jour"}


@router.get("/me/kpis")
async def kpis(auth=Depends(require_ets), db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    eid = auth["ets_id"]
    total = (await db.execute(
        text("SELECT COUNT(*) FROM requetes WHERE etablissement_recommande_id = :id"), {"id": eid}
    )).scalar() or 0
    par_tranche = (await db.execute(text("""
        SELECT tranche_age::text AS k, COUNT(*) AS c FROM requetes
        WHERE etablissement_recommande_id = :id AND tranche_age IS NOT NULL GROUP BY tranche_age
    """), {"id": eid})).fetchall()
    par_specialite = (await db.execute(text("""
        SELECT specialite_recommandee AS k, COUNT(*) AS c FROM requetes
        WHERE etablissement_recommande_id = :id AND specialite_recommandee IS NOT NULL
        GROUP BY specialite_recommandee ORDER BY c DESC LIMIT 8
    """), {"id": eid})).fetchall()
    return {
        "total_recommandations": total,
        "par_tranche_age": {r.k: r.c for r in par_tranche},
        "par_specialite": {r.k: r.c for r in par_specialite},
    }
