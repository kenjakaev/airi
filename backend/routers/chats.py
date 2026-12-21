from typing import Annotated

from fastapi import APIRouter, Depends, status

from backend.dependencies import get_chat_service
from backend.schemas import ChatSummary, MessageOut, RenameRequest
from backend.services import ChatService

router = APIRouter(prefix="/chats", tags=["chats"])

ServiceDep = Annotated[ChatService, Depends(get_chat_service)]


@router.get("", response_model=list[ChatSummary])
async def list_chats(user_id: str, service: ServiceDep):
    return await service.list_chats(user_id)


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
async def get_messages(conversation_id: str, user_id: str, service: ServiceDep):
    return await service.get_messages(user_id, conversation_id)


@router.patch("/{conversation_id}", response_model=ChatSummary)
async def rename_chat(
    conversation_id: str, user_id: str, body: RenameRequest, service: ServiceDep
):
    return await service.rename_chat(user_id, conversation_id, body.name)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat(conversation_id: str, user_id: str, service: ServiceDep):
    await service.delete_chat(user_id, conversation_id)