"""Adaptateur d'accès à la base de connaissance (implémente ports.KnowledgeRepo)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.services import knowledge
from app.services.ports import Embedder


class KnowledgeRepository:
    def __init__(self, db: AsyncSession, embedder: Embedder):
        self._db = db
        self._embedder = embedder

    async def ensure_seed(self) -> None:
        await knowledge.ensure_seed_knowledge(self._db, self._embedder)

    async def search(self, embedding: list[float], limit: int = 5) -> list[dict]:
        return await knowledge.rag_search(embedding, self._db, limit)
