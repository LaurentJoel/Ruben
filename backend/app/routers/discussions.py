from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db

router = APIRouter(prefix="/discussions", tags=["discussions"])

MAX_ACTIVE = 10


async def _archive_oldest_if_full(db: AsyncSession, user_id: str) -> str | None:
    count = (await db.execute(
        text("SELECT COUNT(*) FROM discussions WHERE user_id = :u AND statut = 'active'"),
        {"u": user_id},
    )).scalar() or 0
    if count < MAX_ACTIVE:
        return None
    row = (await db.execute(
        text("SELECT id, titre FROM discussions WHERE user_id = :u AND statut = 'active' "
             "ORDER BY created_at ASC LIMIT 1"),
        {"u": user_id},
    )).first()
    if row:
        await db.execute(
            text("UPDATE discussions SET statut = 'archivee' WHERE id = :id"), {"id": row.id}
        )
        return row.titre or "Discussion sans titre"
    return None


def _apercu(conversation: list) -> str | None:
    for msg in reversed(conversation or []):
        if isinstance(msg.get("content"), str):
            return msg["content"][:90]
    return None


@router.post("")
async def create_discussion(user_id: str, db: AsyncSession = Depends(get_db)):
    archived = await _archive_oldest_if_full(db, user_id)
    row = (await db.execute(
        text("INSERT INTO discussions (user_id, statut) VALUES (:u, 'active') "
             "RETURNING id, titre, statut, created_at"),
        {"u": user_id},
    )).first()
    await db.commit()
    return {
        "id": str(row.id), "titre": row.titre, "statut": row.statut,
        "created_at": row.created_at.isoformat(), "archived_notice": archived,
    }


@router.get("")
async def list_discussions(user_id: str, statut: str = "active", db: AsyncSession = Depends(get_db)):
    if statut not in ("active", "archivee"):
        raise HTTPException(400, "Statut invalide")
    rows = (await db.execute(
        text("SELECT id, titre, statut, conversation, created_at FROM discussions "
             "WHERE user_id = :u AND statut = :s ORDER BY created_at DESC"),
        {"u": user_id, "s": statut},
    )).fetchall()
    return [
        {"id": str(r.id), "titre": r.titre, "statut": r.statut,
         "apercu": _apercu(r.conversation), "created_at": r.created_at.isoformat()}
        for r in rows
    ]


@router.get("/{discussion_id}")
async def get_discussion(discussion_id: str, db: AsyncSession = Depends(get_db)):
    row = (await db.execute(
        text("SELECT id, titre, statut, conversation, created_at FROM discussions WHERE id = :id"),
        {"id": discussion_id},
    )).first()
    if not row:
        raise HTTPException(404, "Discussion introuvable")
    return {
        "id": str(row.id), "titre": row.titre, "statut": row.statut,
        "conversation": row.conversation or [], "created_at": row.created_at.isoformat(),
    }


@router.post("/{discussion_id}/reactivate")
async def reactivate(discussion_id: str, user_id: str, db: AsyncSession = Depends(get_db)):
    row = (await db.execute(
        text("SELECT statut FROM discussions WHERE id = :id AND user_id = :u"),
        {"id": discussion_id, "u": user_id},
    )).first()
    if not row:
        raise HTTPException(404, "Discussion introuvable")
    archived = await _archive_oldest_if_full(db, user_id)
    await db.execute(
        text("UPDATE discussions SET statut = 'active' WHERE id = :id"), {"id": discussion_id}
    )
    await db.commit()
    return {"id": discussion_id, "statut": "active", "archived_notice": archived}
