from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.models import CreateUserRequest, UserResponse

router = APIRouter(prefix="/session", tags=["session"])


@router.post("/user", response_model=UserResponse)
async def create_user(req: CreateUserRequest, db: AsyncSession = Depends(get_db)):
    row = (await db.execute(
        text("INSERT INTO users (prenom, age, arrondissement) "
             "VALUES (:p, :a, :arr) RETURNING id, prenom, age, arrondissement, langue_reponse_preferee"),
        {"p": req.prenom.strip(), "a": req.age, "arr": req.arrondissement.strip()},
    )).first()
    await db.commit()
    return UserResponse(
        id=row.id, prenom=row.prenom, age=row.age,
        arrondissement=row.arrondissement, langue_reponse_preferee=row.langue_reponse_preferee,
    )


@router.get("/user/{user_id}", response_model=UserResponse)
async def get_user(user_id: str, db: AsyncSession = Depends(get_db)):
    row = (await db.execute(
        text("SELECT id, prenom, age, arrondissement, langue_reponse_preferee FROM users WHERE id = :id"),
        {"id": user_id},
    )).first()
    if not row:
        raise HTTPException(404, "Session introuvable")
    return UserResponse(
        id=row.id, prenom=row.prenom, age=row.age,
        arrondissement=row.arrondissement, langue_reponse_preferee=row.langue_reponse_preferee,
    )


@router.patch("/user/{user_id}/langue")
async def set_langue(user_id: str, langue: str | None = None, db: AsyncSession = Depends(get_db)):
    if langue not in (None, "fr", "en"):
        raise HTTPException(400, "Langue non supportée")
    await db.execute(
        text("UPDATE users SET langue_reponse_preferee = :l WHERE id = :id"),
        {"l": langue, "id": user_id},
    )
    await db.commit()
    return {"langue_reponse_preferee": langue}
