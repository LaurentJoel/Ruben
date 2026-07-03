"""Dashboard Super Admin (Ministère de la Santé)."""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_admin

router = APIRouter(prefix="/admin", tags=["admin"])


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
