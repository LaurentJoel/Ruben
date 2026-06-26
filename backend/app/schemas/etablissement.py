from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel


class ServiceDetail(BaseModel):
    id: UUID
    nom: str
    disponible: bool


class WeeklyCount(BaseModel):
    semaine: str
    count: int


class EtablissementDetail(BaseModel):
    id: UUID
    nom: str
    type: str
    adresse: str
    latitude: float
    longitude: float
    telephone: str | None
    services: list[ServiceDetail]
    horaires: dict[str, Any]
    statut: str


class EtablissementUpdate(BaseModel):
    nom: str | None = None
    adresse: str | None = None
    telephone: str | None = None
    horaires: dict[str, Any] | None = None


class EtablissementStats(BaseModel):
    total_recommandations: int
    par_service: dict[str, int]
    par_tranche_age: dict[str, int]
    evolution_hebdomadaire: list[WeeklyCount]
