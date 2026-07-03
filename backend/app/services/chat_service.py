"""
Service applicatif de conversation.

Orchestration pure : dépend uniquement des ports (interfaces). Aucune SQL,
aucun client cloud concret, aucun objet FastAPI. Le routeur se contente de
l'appeler. Entièrement testable en injectant des faux ports.
"""

from __future__ import annotations

from app.schemas.models import ChatRequest, ChatResponse
from app.services import branches
from app.services.ports import (
    IntentClassifier, Translator, Embedder, MedicalReasoner,
    ChatRepo, GeoRepo, KnowledgeRepo,
)


class ChatService:
    def __init__(
        self, *,
        classifier: IntentClassifier, translator: Translator,
        embedder: Embedder, reasoner: MedicalReasoner,
        chat_repo: ChatRepo, geo_repo: GeoRepo, knowledge_repo: KnowledgeRepo,
    ):
        self._classifier = classifier
        self._translator = translator
        self._embedder = embedder
        self._reasoner = reasoner
        self._chat = chat_repo
        self._geo = geo_repo
        self._knowledge = knowledge_repo

    async def handle_message(self, req: ChatRequest) -> ChatResponse:
        discussion_id = str(req.discussion_id)
        disc = await self._chat.load_context(discussion_id)
        conversation = list(disc.conversation or [])
        await self._chat.set_title_if_empty(discussion_id, req.message)

        user_entry = {"role": "user", "content": req.message, "kind": "text"}

        # 1. Intention
        if req.forced_intent:
            intent = req.forced_intent
        else:
            intent = await self._classifier.classify(req.message)
            if intent is None:
                return await self._reply_clarify(discussion_id, conversation, user_entry)

        # 2. Langues
        langue_question = await self._translator.detect(req.message)
        langue_ref = await self._chat.langue_reference()
        langue_cible = disc.langue_reponse_preferee or langue_question

        # 3. Routage
        handlers = {
            "diagnostic": lambda: self._diagnostic(
                discussion_id, req, conversation, user_entry,
                langue_question, langue_ref, langue_cible),
            "medicament": lambda: self._medicament(discussion_id, req, conversation, user_entry),
            "etablissement": lambda: self._etablissement(discussion_id, req, conversation, user_entry),
            "service": lambda: self._service(discussion_id, req, conversation, user_entry),
        }
        return await handlers[intent]()

    # ---------- branches ----------
    async def _reply_clarify(self, discussion_id, conversation, user_entry) -> ChatResponse:
        msg = "Je n'ai pas bien compris votre demande. Que souhaitez-vous faire ?"
        await self._chat.append(discussion_id, conversation,
                                [user_entry, {"role": "assistant", "content": msg, "kind": "clarify"}])
        await self._chat.commit()
        return ChatResponse(kind="clarify", text=msg)

    async def _diagnostic(self, discussion_id, req, conversation, user_entry,
                          langue_question, langue_ref, langue_cible) -> ChatResponse:
        if req.age_sujet is None and not await self._chat.diagnostic_already_scoped(discussion_id):
            msg = ("Pour vous orienter au mieux, pouvez-vous préciser l'âge de la personne "
                   "concernée et son poids approximatif (en kg) ?")
            await self._chat.append(discussion_id, conversation,
                                    [user_entry, {"role": "assistant", "content": msg, "kind": "ask_age_weight"}])
            await self._chat.commit()
            return ChatResponse(kind="ask_age_weight", intention="diagnostic", text=msg)

        search_text = req.message
        if langue_question != langue_ref:
            search_text, _ = await self._translator.translate(req.message, langue_ref, langue_question)

        result = await branches.run_diagnostic(
            search_text, req.latitude, req.longitude,
            embedder=self._embedder, reasoner=self._reasoner,
            knowledge=self._knowledge, geo=self._geo,
        )

        if not result["found"]:
            text_out, degraded = result["text"], None
            if langue_cible != langue_ref:
                text_out, ok = await self._translator.translate(text_out, langue_cible, langue_ref)
                if not ok:
                    degraded = "Traduction indisponible, réponse affichée dans sa langue d'origine."
            await self._chat.persist_requete(discussion_id, req, "diagnostic", None)
            await self._chat.append(discussion_id, conversation,
                                    [user_entry, {"role": "assistant", "content": text_out, "kind": "text"}])
            await self._chat.commit()
            return ChatResponse(kind="text", intention="diagnostic",
                                reasoning=result["reasoning"], text=text_out, degraded_notice=degraded)

        ets = result.get("etablissement")
        ets_id = ets["id"] if ets else None
        await self._chat.persist_requete(
            discussion_id, req, "diagnostic", ets_id,
            diagnostic=result["diagnostic"], specialite=result["specialite"],
            severite=result["severite"], langue_q=langue_question, langue_r=langue_cible)

        orientation = {
            "diagnostic": result["diagnostic"], "specialite": result["specialite"],
            "severite": result["severite"],
            "etablissement": _ets_public(ets) if ets else None,
            "avertissement": result["avertissement"],
        }
        await self._chat.append(discussion_id, conversation,
                                [user_entry, {"role": "assistant", "content": orientation, "kind": "orientation"}])
        await self._chat.commit()
        return ChatResponse(kind="orientation", intention="diagnostic",
                            reasoning=result["reasoning"], orientation=orientation)

    async def _medicament(self, discussion_id, req, conversation, user_entry) -> ChatResponse:
        term = branches.extract_term(req.message)
        results = await self._geo.find_medicament_stock(term, req.latitude, req.longitude)
        await self._chat.persist_requete(discussion_id, req, "medicament", None)
        if not results:
            return await self._reply_text(
                discussion_id, conversation, user_entry, "medicament",
                f"Aucun établissement ne semble disposer de « {term} » actuellement à proximité.",
                [f"Recherche du médicament : {term}"])
        await self._chat.append(discussion_id, conversation,
                                [user_entry, {"role": "assistant", "content": results, "kind": "medicaments"}])
        await self._chat.commit()
        return ChatResponse(kind="medicaments", intention="medicament",
                            reasoning=[f"Recherche du médicament : {term}", "Tri par proximité"],
                            medicaments=results)

    async def _etablissement(self, discussion_id, req, conversation, user_entry) -> ChatResponse:
        type_filtre = _detect_type(req.message)
        results = await self._geo.find_etablissements(req.latitude, req.longitude, type_filtre)
        await self._chat.persist_requete(discussion_id, req, "etablissement", None)
        if not results:
            return await self._reply_text(
                discussion_id, conversation, user_entry, "etablissement",
                "Aucun établissement validé n'a été trouvé dans votre zone.", [])
        items = [_ets_public(r) for r in results]
        await self._chat.append(discussion_id, conversation,
                                [user_entry, {"role": "assistant", "content": items, "kind": "etablissements"}])
        await self._chat.commit()
        return ChatResponse(kind="etablissements", intention="etablissement",
                            reasoning=["Recherche des établissements proches"], etablissements=items)

    async def _service(self, discussion_id, req, conversation, user_entry) -> ChatResponse:
        term = branches.extract_term(req.message)
        results = await self._geo.find_by_service(term, req.latitude, req.longitude)
        await self._chat.persist_requete(discussion_id, req, "service", None)
        if not results:
            return await self._reply_text(
                discussion_id, conversation, user_entry, "service",
                f"Aucun établissement ne propose le service « {term} » à proximité.", [])
        items = [_ets_public(r) for r in results]
        await self._chat.append(discussion_id, conversation,
                                [user_entry, {"role": "assistant", "content": items, "kind": "services"}])
        await self._chat.commit()
        return ChatResponse(kind="services", intention="service",
                            reasoning=[f"Recherche du service : {term}"], services=items)

    async def _reply_text(self, discussion_id, conversation, user_entry, intention, msg, reasoning) -> ChatResponse:
        await self._chat.append(discussion_id, conversation,
                                [user_entry, {"role": "assistant", "content": msg, "kind": "text"}])
        await self._chat.commit()
        return ChatResponse(kind="text", intention=intention, text=msg, reasoning=reasoning)


def _detect_type(message: str) -> str | None:
    m = message.lower()
    for key, val in [("hôpital", "hopital"), ("hopital", "hopital"), ("clinique", "clinique"),
                     ("pharmacie", "pharmacie"), ("laboratoire", "laboratoire")]:
        if key in m:
            return val
    return None


def _ets_public(r: dict) -> dict:
    return {
        "id": str(r["id"]), "nom": r["nom"], "type": r["type"],
        "arrondissement": r["arrondissement"], "distance_km": r.get("distance_km"),
        "telephone": r.get("telephone"), "latitude": r["latitude"], "longitude": r["longitude"],
    }
