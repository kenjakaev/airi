from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints


class ChatRequest(BaseModel):
    user_id: str
    conversation_id: str
    message: str


class ChatResponse(BaseModel):
    user_id: str
    conversation_id: str
    response: str


class ChatSummary(BaseModel):
    """One row of the chat list."""

    model_config = ConfigDict(from_attributes=True)  # can be built from ORM objects

    id: str
    name: str | None
    created_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role: str
    content: str


class RenameRequest(BaseModel):
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]