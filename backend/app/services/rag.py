from __future__ import annotations

import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

log = logging.getLogger(__name__)

RAG_THRESHOLD = 0.7
RAG_TOP_K = 5


class RagDocument:
    def __init__(self, id, content: str, metadata: dict, similarity: float):
        self.id = id
        self.content = content
        self.metadata = metadata
        self.similarity = similarity


async def rag_search(embedding: list[float], session: AsyncSession) -> list[RagDocument]:
    vector_str = "[" + ",".join(str(x) for x in embedding) + "]"
    sql = text("""
        SELECT id, content, metadata,
               1 - (embedding <=> :vec::vector) AS similarity
        FROM medical_knowledge
        WHERE 1 - (embedding <=> :vec::vector) >= :threshold
        ORDER BY embedding <=> :vec::vector
        LIMIT :top_k
    """)
    result = await session.execute(sql, {"vec": vector_str, "threshold": RAG_THRESHOLD, "top_k": RAG_TOP_K})
    rows = result.fetchall()
    return [RagDocument(r.id, r.content, r.metadata or {}, float(r.similarity)) for r in rows]


def extract_candidates(docs: list[RagDocument]) -> list[str]:
    seen: set[str] = set()
    candidates: list[str] = []
    for doc in docs:
        spec = doc.metadata.get("specialite", "")
        if spec and spec not in seen:
            seen.add(spec)
            candidates.append(spec)
    return candidates
