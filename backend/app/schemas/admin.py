from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ServiceCount(BaseModel):
    service: str
    count: int


class SymptomeDemographie(BaseModel):
    symptome: str
    tranche_age: str
    sexe: str
    count: int


class AdminStats(BaseModel):
    total_requetes: int
    utilisateurs_uniques: int
    services_plus_recommandes: list[ServiceCount]
    symptomes_par_demographie: list[SymptomeDemographie]


class RequeteFilter(BaseModel):
    date_debut: datetime | None = None
    date_fin: datetime | None = None
    zone: str | None = None
    type_etablissement: str | None = None
