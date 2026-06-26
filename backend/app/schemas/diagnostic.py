from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class DiagnosticStartRequest(BaseModel):
    prompt: str = Field(min_length=10, max_length=2000)
    tranche_age: Literal["0-17", "18-24", "25-34", "35-44", "45-54", "55+"]
    sexe: Literal["masculin", "feminin"]
    latitude: float
    longitude: float


class ClarificationQuestion(BaseModel):
    id: str
    texte: str
    type: Literal["radio", "checkbox"]
    options: list[str]


class DiagnosticStartResponse(BaseModel):
    session_id: UUID
    questions: list[ClarificationQuestion]


class DiagnosticAnswerRequest(BaseModel):
    session_id: UUID
    reponses: dict[str, str | list[str]]


class EtablissementResult(BaseModel):
    id: UUID
    nom: str
    distance_km: float
    adresse: str
    telephone: str | None
    score: float


class DiagnosticAnswerResponse(BaseModel):
    diagnostic: str
    specialite: str
    severite: Literal["critique", "eleve", "modere", "faible"]
    explication: str
    medicaments: list[str]
    etablissements: list[EtablissementResult]
