from __future__ import annotations

from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


# ---------- Session / utilisateur ----------
class CreateUserRequest(BaseModel):
    prenom: str = Field(min_length=1, max_length=80)
    age: int = Field(ge=0, le=120)
    arrondissement: str = Field(min_length=1, max_length=120)


class UserResponse(BaseModel):
    id: UUID
    prenom: str
    age: int
    arrondissement: str
    langue_reponse_preferee: Optional[str] = None


# ---------- Discussions ----------
class DiscussionSummary(BaseModel):
    id: UUID
    titre: Optional[str]
    statut: str
    apercu: Optional[str] = None
    created_at: str


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: Any
    kind: str = "text"  # text | orientation | medicaments | etablissements | services | clarify


# ---------- Chat ----------
class ChatRequest(BaseModel):
    discussion_id: UUID
    message: str = Field(min_length=1, max_length=2000)
    # optional lat/lon from browser geolocation
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    # for diagnostic follow-up when age/weight already asked
    age_sujet: Optional[int] = Field(default=None, ge=0, le=120)
    poids_sujet_kg: Optional[float] = Field(default=None, ge=0, le=400)
    forced_intent: Optional[Literal["diagnostic", "medicament", "etablissement", "service"]] = None


class OrientationCard(BaseModel):
    diagnostic: str
    specialite: str
    severite: Literal["critique", "eleve", "modere", "faible"]
    etablissement: Optional["EtablissementItem"] = None
    avertissement: str


class EtablissementItem(BaseModel):
    id: UUID
    nom: str
    type: str
    arrondissement: str
    distance_km: Optional[float] = None
    telephone: Optional[str] = None
    latitude: float
    longitude: float


class MedicamentItem(BaseModel):
    etablissement: str
    arrondissement: str
    disponibilite: Literal["disponible", "stock_faible", "indisponible"]
    date_maj: str
    latitude: float
    longitude: float


class ChatResponse(BaseModel):
    kind: Literal["text", "clarify", "ask_age_weight", "orientation", "medicaments", "etablissements", "services"]
    intention: Optional[str] = None
    reasoning: list[str] = []
    text: Optional[str] = None
    orientation: Optional[OrientationCard] = None
    medicaments: Optional[list[MedicamentItem]] = None
    etablissements: Optional[list[EtablissementItem]] = None
    services: Optional[list[EtablissementItem]] = None
    degraded_notice: Optional[str] = None


# ---------- Auth ----------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: Literal["ets", "super_admin"]
    must_change_password: bool = False
    etablissement_id: Optional[UUID] = None


# ---------- Webhook Kobo ----------
class KoboPayload(BaseModel):
    nom: str
    type_etablissement: Literal["hopital", "clinique", "pharmacie", "laboratoire"]
    email: EmailStr
    telephone: Optional[str] = None
    arrondissement: str
    latitude: float
    longitude: float
    kobo_submission_id: Optional[str] = None
    nombre_lits: Optional[int] = None
    garde_permanente: Optional[bool] = None


OrientationCard.model_rebuild()
