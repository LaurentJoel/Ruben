"""
Ports (interfaces) — le cœur du découplage.

Les services métier dépendent de ces Protocols, jamais des implémentations
concrètes (cloud_clients, repositories). On peut donc remplacer n'importe quelle
brique (vrai cloud ↔ mock de test ↔ autre fournisseur) sans toucher au métier.

Les Protocols sont structurels : une classe qui expose les bonnes méthodes les
satisfait automatiquement, sans héritage.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


# ----- Capacités IA -----
@runtime_checkable
class IntentClassifier(Protocol):
    # Retourne None quand l'intention est ambiguë (→ le service demande à l'utilisateur).
    async def classify(self, message: str) -> str | None: ...


@runtime_checkable
class TextGenerator(Protocol):
    async def generate(self, prompt: str, system: str = "") -> str: ...


@runtime_checkable
class Embedder(Protocol):
    async def embed(self, text: str) -> list[float]: ...


@runtime_checkable
class MedicalReasoner(Protocol):
    async def reason(self, prompt: str, system: str) -> str: ...


@runtime_checkable
class Translator(Protocol):
    async def detect(self, text: str) -> str: ...
    async def translate(self, text: str, target: str, source: str | None = None) -> tuple[str, bool]: ...


# ----- Accès aux données (gateways / repositories) -----
class KnowledgeRepo(Protocol):
    async def ensure_seed(self) -> None: ...
    async def search(self, embedding: list[float], limit: int = 5) -> list[dict]: ...


class GeoRepo(Protocol):
    async def find_etablissements(self, lat, lon, type_filtre=None, limit=8) -> list[dict]: ...
    async def find_by_service(self, term: str, lat, lon, limit=8) -> list[dict]: ...
    async def nearest_with_service(self, term: str, lat, lon) -> dict | None: ...
    async def find_medicament_stock(self, term: str, lat, lon, limit=8) -> list[dict]: ...


class ChatRepo(Protocol):
    async def load_context(self, discussion_id: str): ...
    async def set_title_if_empty(self, discussion_id: str, message: str) -> None: ...
    async def append(self, discussion_id: str, conversation: list, entries: list) -> None: ...
    async def diagnostic_already_scoped(self, discussion_id: str) -> bool: ...
    async def langue_reference(self) -> str: ...
    async def persist_requete(self, discussion_id, req, intention, ets_id, **fields) -> None: ...
    async def commit(self) -> None: ...
