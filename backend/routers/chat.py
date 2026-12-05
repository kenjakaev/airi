import json
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from backend.dependencies import get_chat_service
from backend.schemas import ChatRequest, ChatResponse
from backend.services import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/history")
async def history_check(
    service: Annotated[ChatService, Depends(get_chat_service)]
):
    return [
        {
            "user_id": user_id,
            "conversation_id": conversation_id,
            "messages": history,
        }
        for (user_id, conversation_id), history
        in service.conversations.items()
    ]


@router.post("", response_model=ChatResponse)
async def send_message(
    body: ChatRequest,
    service: Annotated[ChatService, Depends(get_chat_service)],
):
    answer = await service.process_message(
        body.user_id, 
        body.conversation_id, 
        body.message
    )

    return ChatResponse(
        user_id=body.user_id,
        conversation_id=body.conversation_id,
        response=answer
    )


@router.post("/stream")
async def send_stream_message(
    body: ChatRequest,
    service: Annotated[ChatService, Depends(get_chat_service)],
):
    async def event_stream():
        async for kind, line in service.process_stream_message(
            body.user_id, 
            body.conversation_id,
            body.message
        ):
            yield json.dumps({"type": kind, "content": line}) + "\n"

    return StreamingResponse(event_stream(), media_type="application/x-ndjson")