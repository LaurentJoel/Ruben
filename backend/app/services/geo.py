"""Requêtes géospatiales (PostGIS) pour les branches medicament / etablissement / service."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# Position par défaut : centre de Yaoundé, si l'utilisateur n'a pas partagé sa position.
DEFAULT_POINT = (11.5021, 3.8480)  # (lon, lat)


def _point(lat: float | None, lon: float | None) -> tuple[float, float]:
    if lat is None or lon is None:
        return DEFAULT_POINT
    return (lon, lat)


async def find_etablissements(
    db: AsyncSession, lat: float | None, lon: float | None,
    type_filtre: str | None = None, limit: int = 8,
) -> list[dict]:
    lon_, lat_ = _point(lat, lon)
    rows = (await db.execute(
        text("""
            SELECT id, nom, type_etablissement, arrondissement, telephone,
                   ST_Y(localisation) AS lat, ST_X(localisation) AS lon,
                   ST_Distance(localisation::geography,
                               ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography) / 1000.0 AS distance_km
            FROM etablissements
            WHERE statut_etablissement = 'valide'
              AND (:type_filtre IS NULL OR type_etablissement = :type_filtre)
            ORDER BY distance_km ASC
            LIMIT :limit
        """),
        {"lon": lon_, "lat": lat_, "type_filtre": type_filtre, "limit": limit},
    )).fetchall()
    return [_ets_row(r) for r in rows]


async def find_by_service(
    db: AsyncSession, service_term: str, lat: float | None, lon: float | None, limit: int = 8,
) -> list[dict]:
    lon_, lat_ = _point(lat, lon)
    rows = (await db.execute(
        text("""
            SELECT DISTINCT e.id, e.nom, e.type_etablissement, e.arrondissement, e.telephone,
                   ST_Y(e.localisation) AS lat, ST_X(e.localisation) AS lon,
                   ST_Distance(e.localisation::geography,
                               ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography) / 1000.0 AS distance_km
            FROM etablissement_services es
            JOIN etablissements e ON e.id = es.etablissement_id
            JOIN services s ON s.id = es.service_id
            WHERE e.statut_etablissement = 'valide'
              AND s.nom % :term
            ORDER BY distance_km ASC
            LIMIT :limit
        """),
        {"lon": lon_, "lat": lat_, "term": service_term, "limit": limit},
    )).fetchall()
    return [_ets_row(r) for r in rows]


async def nearest_with_service(
    db: AsyncSession, service_term: str, lat: float | None, lon: float | None,
) -> dict | None:
    results = await find_by_service(db, service_term, lat, lon, limit=1)
    return results[0] if results else None


async def find_medicament_stock(
    db: AsyncSession, term: str, lat: float | None, lon: float | None, limit: int = 8,
) -> list[dict]:
    lon_, lat_ = _point(lat, lon)
    rows = (await db.execute(
        text("""
            SELECT e.nom AS ets_nom, e.arrondissement, sm.quantite, sm.seuil_bas, sm.date_maj,
                   ST_Y(e.localisation) AS lat, ST_X(e.localisation) AS lon,
                   ST_Distance(e.localisation::geography,
                               ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography) / 1000.0 AS distance_km
            FROM stocks_medicaments sm
            JOIN etablissements e ON e.id = sm.etablissement_id
            WHERE e.statut_etablissement = 'valide'
              AND sm.nom_medicament % :term
            ORDER BY distance_km ASC
            LIMIT :limit
        """),
        {"lon": lon_, "lat": lat_, "term": term, "limit": limit},
    )).fetchall()
    out = []
    for r in rows:
        out.append({
            "etablissement": r.ets_nom,
            "arrondissement": r.arrondissement,
            "disponibilite": _availability(r.quantite, r.seuil_bas),
            "date_maj": r.date_maj.isoformat() if r.date_maj else "",
            "latitude": float(r.lat),
            "longitude": float(r.lon),
        })
    return out


def _availability(quantite: int, seuil_bas: int) -> str:
    if quantite <= 0:
        return "indisponible"
    if quantite < seuil_bas:
        return "stock_faible"
    return "disponible"


def _ets_row(r) -> dict:
    return {
        "id": r.id,
        "nom": r.nom,
        "type": r.type_etablissement,
        "arrondissement": r.arrondissement,
        "telephone": r.telephone,
        "distance_km": round(float(r.distance_km), 1),
        "latitude": float(r.lat),
        "longitude": float(r.lon),
    }
