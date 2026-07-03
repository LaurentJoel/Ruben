"""Contrôleur HTTP mince : délègue toute la logique au ChatService injecté."""

from fastapi import APIRouter, Depends

from app.core.providers import get_chat_service
from app.schemas.models import ChatRequest, ChatResponse
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/message", response_model=ChatResponse)
async def chat_message(
    req: ChatRequest,
    service: ChatService = Depends(get_chat_service),
) -> ChatResponse:
    return await service.handle_message(req)
