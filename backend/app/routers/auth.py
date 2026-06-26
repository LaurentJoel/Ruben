from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.security import verify_password, hash_password, create_access_token
from app.core.config import settings
from app.models.compte_ets import CompteEts
from app.schemas.auth import LoginRequest, LoginResponse, ChangePasswordRequest

router = APIRouter(prefix="/auth", tags=["auth"])

_GENERIC_401 = "Identifiants incorrects"


@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CompteEts).where(CompteEts.email == req.email))
    compte = result.scalar_one_or_none()

    if not compte:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=_GENERIC_401)

    # Check lock
    if compte.locked_until and compte.locked_until > datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Compte temporairement verrouillé. Réessayez plus tard.",
        )

    if not verify_password(req.password, compte.password_hash):
        compte.failed_attempts += 1
        if compte.failed_attempts >= settings.MAX_LOGIN_ATTEMPTS:
            from datetime import timedelta
            compte.locked_until = datetime.now(timezone.utc) + timedelta(minutes=30)
        await db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=_GENERIC_401)

    # Reset on success
    compte.failed_attempts = 0
    compte.locked_until = None
    await db.commit()

    token = create_access_token({"sub": str(compte.id), "ets_id": str(compte.etablissement_id)})
    return LoginResponse(
        access_token=token,
        must_change_password=compte.must_change_password,
    )


@router.post("/change-password")
async def change_password(
    req: ChangePasswordRequest,
    compte: CompteEts = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(req.old_password, compte.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=_GENERIC_401)

    compte.password_hash = hash_password(req.new_password)
    compte.must_change_password = False
    await db.commit()
    return {"message": "Mot de passe mis à jour avec succès"}
