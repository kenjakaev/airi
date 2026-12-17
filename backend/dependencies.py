from fastapi import Request

from backend.services import ChatService


def get_chat_service(request: Request) -> ChatService:
    return request.app.state.chat_service
