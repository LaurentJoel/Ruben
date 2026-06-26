from __future__ import annotations

import logging
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

log = logging.getLogger(__name__)

PRIMARY_RADIUS_KM = 10
FALLBACK_RADIUS_KM = 20
TOP_K = 5


@dataclass
class EtablissementScored:
    id: str
    nom: str
    distance_km: float
    adresse: str
    telephone: str | None
    score: float


async def geospatial_search(
    specialite: str,
    lat: float,
    lon: float,
    session: AsyncSession,
) -> list[EtablissementScored]:
    results = await _search(specialite, lat, lon, PRIMARY_RADIUS_KM, session)
    if not results:
        results = await _search(specialite, lat, lon, FALLBACK_RADIUS_KM, session)
    return results


async def _search(
    specialite: str,
    lat: float,
    lon: float,
    radius_km: int,
    session: AsyncSession,
) -> list[EtablissementScored]:
    radius_m = radius_km * 1000
    sql = text("""
        SELECT
            e.id,
            e.nom,
            e.adresse,
            e.telephone,
            ST_Distance(
                e.localisation::geography,
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
            ) / 1000.0 AS distance_km,
            COUNT(es.id) FILTER (WHERE es.disponible = true) AS services_correspondants,
            COUNT(es.id) AS services_total,
            BOOL_OR(es.disponible) AS disponible
        FROM etablissements e
        JOIN etablissement_services es ON es.etablissement_id = e.id
        JOIN services s ON s.id = es.service_id
        WHERE
            e.statut = 'valide'
            AND s.nom = :specialite
            AND ST_DWithin(
                e.localisation::geography,
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
                :radius_m
            )
        GROUP BY e.id, e.nom, e.adresse, e.telephone, distance_km
        ORDER BY distance_km
    """)

    result = await session.execute(sql, {
        "lat": lat,
        "lon": lon,
        "specialite": specialite,
        "radius_m": radius_m,
    })
    rows = result.fetchall()

    scored: list[EtablissementScored] = []
    services_recherches = 1  # searching for 1 specialite
    for row in rows:
        dist = float(row.distance_km)
        services_corr = int(row.services_correspondants) if row.services_correspondants else 0
        disponible_val = 1.0 if row.disponible else 0.5
        score = (
            0.5 * (services_corr / services_recherches)
            + 0.3 * (1 - dist / radius_km)
            + 0.2 * disponible_val
        )
        scored.append(EtablissementScored(
            id=str(row.id),
            nom=row.nom,
            distance_km=dist,
            adresse=row.adresse,
            telephone=row.telephone,
            score=score,
        ))

    scored.sort(key=lambda x: x.score, reverse=True)
    return scored[:TOP_K]
