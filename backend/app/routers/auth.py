from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import verify_password, create_access_token
from app.core.config import settings
from app.schemas.models import LoginRequest, LoginResponse

router = APIRouter(prefix="/auth", tags=["auth"])

GENERIC = "Email ou mot de passe incorrect"


@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    # 1. Super admin ?
    admin = (await db.execute(
        text("SELECT id, mot_de_passe_hash FROM super_admins WHERE email = :e"),
        {"e": req.email},
    )).first()
    if admin and verify_password(req.password, admin.mot_de_passe_hash):
        token = create_access_token({"sub": str(admin.id), "role": "super_admin"})
        return LoginResponse(access_token=token, role="super_admin")

    # 2. Responsable établissement ?
    ets = (await db.execute(
        text("SELECT id, mot_de_passe_hash, statut_etablissement FROM etablissements WHERE email = :e"),
        {"e": req.email},
    )).first()
    if ets and verify_password(req.password, ets.mot_de_passe_hash):
        if ets.statut_etablissement == "refuse":
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                "Votre établissement n'a pas été validé. Contactez le support.",
            )
        token = create_access_token({"sub": str(ets.id), "role": "ets", "ets_id": str(ets.id)})
        must_change = verify_password(settings.ETS_DEFAULT_PASSWORD, ets.mot_de_passe_hash)
        return LoginResponse(access_token=token, role="ets",
                             must_change_password=must_change, etablissement_id=ets.id)

    raise HTTPException(status.HTTP_401_UNAUTHORIZED, GENERIC)
