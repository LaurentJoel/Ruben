from typing import Any, Literal

from pydantic import BaseModel, EmailStr


class KoboWebhookPayload(BaseModel):
    nom: str
    type: Literal["hopital", "clinique", "pharmacie", "laboratoire"]
    adresse: str
    latitude: float
    longitude: float
    email: EmailStr
    telephone: str | None = None
    services: list[str] = []
    horaires: dict[str, Any] = {}
