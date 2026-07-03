"""
Adaptateur d'accès aux discussions / requêtes (implémente ports.ChatRepo).

Toute la SQL de la conversation vit ici — le service métier ne connaît
que des méthodes, jamais du SQL.
"""

from __future__ import annotations

import json

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

TRANCHES = [(5, "0-5"), (17, "6-17"), (34, "18-34"), (54, "35-54"), (200, "55+")]


def tranche_for_age(age: int) -> str:
    for ceil, label in TRANCHES:
        if age <= ceil:
            return label
    return "55+"


class ChatRepository:
    def __init__(self, db: AsyncSession):
        self._db = db

    async def load_context(self, discussion_id: str):
        disc = (await self._db.execute(
            text("SELECT d.id, d.user_id, d.titre, d.conversation, u.langue_reponse_preferee "
                 "FROM discussions d JOIN users u ON u.id = d.user_id WHERE d.id = :id"),
            {"id": discussion_id},
        )).first()
        if not disc:
            raise HTTPException(404, "Discussion introuvable")
        return disc

    async def set_title_if_empty(self, discussion_id: str, message: str) -> None:
        await self._db.execute(
            text("UPDATE discussions SET titre = :t WHERE id = :id AND titre IS NULL"),
            {"t": message.strip()[:48], "id": discussion_id},
        )

    async def append(self, discussion_id: str, conversation: list, entries: list) -> None:
        conversation.extend(entries)
        await self._db.execute(
            text("UPDATE discussions SET conversation = :c::jsonb WHERE id = :id"),
            {"c": json.dumps(conversation), "id": discussion_id},
        )

    async def diagnostic_already_scoped(self, discussion_id: str) -> bool:
        n = (await self._db.execute(
            text("SELECT COUNT(*) FROM requetes WHERE discussion_id = :d "
                 "AND intention = 'diagnostic' AND age_sujet IS NOT NULL"),
            {"d": discussion_id},
        )).scalar() or 0
        return n > 0

    async def langue_reference(self) -> str:
        v = (await self._db.execute(
            text("SELECT valeur FROM parametres_systeme WHERE cle = 'langue_reference_active'")
        )).scalar()
        return v or "fr"

    async def persist_requete(self, discussion_id, req, intention, ets_id, *,
                              diagnostic=None, specialite=None, severite=None,
                              langue_q=None, langue_r=None) -> None:
        tranche = tranche_for_age(req.age_sujet) if req.age_sujet is not None else None
        await self._db.execute(
            text("""
                INSERT INTO requetes
                  (discussion_id, prompt, intention, age_sujet, poids_sujet_kg, tranche_age,
                   diagnostic, specialite_recommandee, severite, etablissement_recommande_id,
                   langue_question, langue_reponse)
                VALUES
                  (:d, :p, :i, :age, :poids, :tranche, :diag, :spec, :sev, :ets, :lq, :lr)
            """),
            {"d": discussion_id, "p": req.message, "i": intention, "age": req.age_sujet,
             "poids": req.poids_sujet_kg, "tranche": tranche, "diag": diagnostic,
             "spec": specialite, "sev": severite, "ets": ets_id, "lq": langue_q, "lr": langue_r},
        )

    async def commit(self) -> None:
        await self._db.commit()
