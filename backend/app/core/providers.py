"""
Composition root — l'UNIQUE endroit où les implémentations concrètes sont
liées aux ports. Changer de fournisseur (cloud ↔ mock) se fait ici seulement.

Les routeurs déclarent `service: ChatService = Depends(get_chat_service)` et
n'ont aucune connaissance des classes concrètes.
"""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services import cloud_clients
from app.services.ports import (
    IntentClassifier, TextGenerator, Embedder, MedicalReasoner, Translator,
)
from app.repositories.chat_repo import ChatRepository
from app.repositories.geo_repo import GeoRepository
from app.repositories.knowledge_repo import KnowledgeRepository
from app.repositories.dataset_repo import DatasetRepository
from app.services.chat_service import ChatService


# ----- Adaptateurs IA (singletons, sans état par requête) -----
def get_classifier() -> IntentClassifier:
    return cloud_clients.llm_client


def get_generator() -> TextGenerator:
    return cloud_clients.llm_client


def get_embedder() -> Embedder:
    return cloud_clients.embedding_client


def get_reasoner() -> MedicalReasoner:
    return cloud_clients.medical_llm


def get_translator() -> Translator:
    return cloud_clients.translate_client


# ----- Repositories (liés à la session de la requête) -----
def get_chat_repo(db: AsyncSession = Depends(get_db)) -> ChatRepository:
    return ChatRepository(db)


def get_geo_repo(db: AsyncSession = Depends(get_db)) -> GeoRepository:
    return GeoRepository(db)


def get_knowledge_repo(
    db: AsyncSession = Depends(get_db),
    embedder: Embedder = Depends(get_embedder),
) -> KnowledgeRepository:
    return KnowledgeRepository(db, embedder)


def get_dataset_repo(db: AsyncSession = Depends(get_db)) -> DatasetRepository:
    return DatasetRepository(db)


# ----- Service applicatif -----
def get_chat_service(
    classifier: IntentClassifier = Depends(get_classifier),
    translator: Translator = Depends(get_translator),
    embedder: Embedder = Depends(get_embedder),
    reasoner: MedicalReasoner = Depends(get_reasoner),
    chat_repo: ChatRepository = Depends(get_chat_repo),
    geo_repo: GeoRepository = Depends(get_geo_repo),
    knowledge_repo: KnowledgeRepository = Depends(get_knowledge_repo),
) -> ChatService:
    return ChatService(
        classifier=classifier, translator=translator, embedder=embedder, reasoner=reasoner,
        chat_repo=chat_repo, geo_repo=geo_repo, knowledge_repo=knowledge_repo,
    )
