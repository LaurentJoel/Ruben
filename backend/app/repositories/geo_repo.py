"""Adaptateur d'accès géospatial (implémente ports.GeoRepo)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.services import geo


class GeoRepository:
    def __init__(self, db: AsyncSession):
        self._db = db

    async def find_etablissements(self, lat, lon, type_filtre=None, limit=8) -> list[dict]:
        return await geo.find_etablissements(self._db, lat, lon, type_filtre, limit)

    async def find_by_service(self, term: str, lat, lon, limit=8) -> list[dict]:
        return await geo.find_by_service(self._db, term, lat, lon, limit)

    async def nearest_with_service(self, term: str, lat, lon) -> dict | None:
        return await geo.nearest_with_service(self._db, term, lat, lon)

    async def find_medicament_stock(self, term: str, lat, lon, limit=8) -> list[dict]:
        return await geo.find_medicament_stock(self._db, term, lat, lon, limit)
