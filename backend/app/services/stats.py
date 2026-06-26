from __future__ import annotations

from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.etablissement import EtablissementStats, WeeklyCount
from app.schemas.admin import AdminStats, ServiceCount, SymptomeDemographie


async def get_etablissement_stats(etablissement_id: str, session: AsyncSession) -> EtablissementStats:
    total_res = await session.execute(
        text("SELECT COUNT(*) FROM requetes WHERE etablissement_recommande_id = :eid"),
        {"eid": etablissement_id},
    )
    total = int(total_res.scalar() or 0)

    svc_res = await session.execute(text("""
        SELECT s.nom, COUNT(r.id) AS cnt
        FROM requetes r
        JOIN etablissements e ON e.id = r.etablissement_recommande_id
        JOIN etablissement_services es ON es.etablissement_id = e.id
        JOIN services s ON s.id = es.service_id
        WHERE r.etablissement_recommande_id = :eid
        GROUP BY s.nom
    """), {"eid": etablissement_id})
    par_service = {row.nom: int(row.cnt) for row in svc_res.fetchall()}

    age_res = await session.execute(text("""
        SELECT tranche_age, COUNT(*) AS cnt
        FROM requetes
        WHERE etablissement_recommande_id = :eid
        GROUP BY tranche_age
    """), {"eid": etablissement_id})
    par_tranche_age = {row.tranche_age: int(row.cnt) for row in age_res.fetchall()}

    week_res = await session.execute(text("""
        SELECT to_char(date_trunc('week', created_at), 'IYYY-IW') AS semaine, COUNT(*) AS cnt
        FROM requetes
        WHERE etablissement_recommande_id = :eid
        GROUP BY semaine
        ORDER BY semaine
    """), {"eid": etablissement_id})
    evolution = [WeeklyCount(semaine=row.semaine, count=int(row.cnt)) for row in week_res.fetchall()]

    return EtablissementStats(
        total_recommandations=total,
        par_service=par_service,
        par_tranche_age=par_tranche_age,
        evolution_hebdomadaire=evolution,
    )


async def get_admin_stats(session: AsyncSession) -> AdminStats:
    total_res = await session.execute(text("SELECT COUNT(*) FROM requetes"))
    total = int(total_res.scalar() or 0)

    unique_res = await session.execute(text("SELECT COUNT(DISTINCT id) FROM requetes"))
    unique = int(unique_res.scalar() or 0)

    svc_res = await session.execute(text("""
        SELECT specialite_recommandee AS service, COUNT(*) AS cnt
        FROM requetes
        WHERE specialite_recommandee IS NOT NULL
        GROUP BY specialite_recommandee
        ORDER BY cnt DESC
        LIMIT 10
    """))
    services = [ServiceCount(service=r.service, count=int(r.cnt)) for r in svc_res.fetchall()]

    demo_res = await session.execute(text("""
        SELECT specialite_recommandee AS symptome, tranche_age, sexe, COUNT(*) AS cnt
        FROM requetes
        WHERE specialite_recommandee IS NOT NULL
        GROUP BY specialite_recommandee, tranche_age, sexe
        ORDER BY cnt DESC
        LIMIT 50
    """))
    demo = [
        SymptomeDemographie(symptome=r.symptome, tranche_age=r.tranche_age, sexe=r.sexe, count=int(r.cnt))
        for r in demo_res.fetchall()
    ]

    return AdminStats(
        total_requetes=total,
        utilisateurs_uniques=unique,
        services_plus_recommandes=services,
        symptomes_par_demographie=demo,
    )


async def get_filtered_requetes(
    session: AsyncSession,
    date_debut: datetime | None = None,
    date_fin: datetime | None = None,
    type_etablissement: str | None = None,
):
    conditions = ["1=1"]
    params: dict = {}
    if date_debut:
        conditions.append("r.created_at >= :date_debut")
        params["date_debut"] = date_debut
    if date_fin:
        conditions.append("r.created_at <= :date_fin")
        params["date_fin"] = date_fin
    if type_etablissement:
        conditions.append("e.type = :type_ets")
        params["type_ets"] = type_etablissement

    where = " AND ".join(conditions)
    sql = text(f"""
        SELECT r.id, r.prompt, r.tranche_age, r.sexe, r.diagnostic,
               r.specialite_recommandee, r.severite, r.created_at
        FROM requetes r
        LEFT JOIN etablissements e ON e.id = r.etablissement_recommande_id
        WHERE {where}
        ORDER BY r.created_at DESC
    """)
    result = await session.execute(sql, params)
    return result.fetchall()
