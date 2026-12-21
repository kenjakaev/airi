from collections.abc import AsyncIterator

from backend.llm import LLMClient
from backend.models import Conversation, Message
from backend.repositories import ConversationRepository

TITLE_LENGTH = 40


class ChatNotFoundError(Exception):
    """The chat does not exist or belongs to another user."""


def make_title(message: str) -> str | None:
    """A chat title from its first message: one line, at most TITLE_LENGTH chars."""
    text = " ".join(message.split())
    if len(text) <= TITLE_LENGTH:
        return text or None
    return text[:TITLE_LENGTH].rstrip() + "…"


class ChatService:
    def __init__(self, llm: LLMClient, repo: ConversationRepository) -> None:
        self.llm = llm
        self.repo = repo

    # --- talking to the model ---

    async def _start_turn(
        self, user_id: str, conversation_id: str, message: str
    ) -> list[dict[str, str]]:
        """Save the user's message and return the whole history in Ollama's format."""
        await self.repo.get_or_create(conversation_id, user_id, make_title(message))
        await self.repo.add_message(conversation_id, "user", message)

        messages = await self.repo.list_messages(conversation_id)
        return [{"role": m.role, "content": m.content} for m in messages]

    async def process_message(
        self, user_id: str, conversation_id: str, message: str
    ) -> str:
        history = await self._start_turn(user_id, conversation_id, message)

        answer = await self.llm.chat(history)
        await self.repo.add_message(conversation_id, "assistant", answer)
        return answer

    async def process_stream_message(
        self, user_id: str, conversation_id: str, message: str
    ) -> AsyncIterator[tuple[str, str]]:
        history = await self._start_turn(user_id, conversation_id, message)

        parts: list[str] = []
        async for kind, text in self.llm.stream_chat(history):
            if kind == "answer":
                parts.append(text)
            yield kind, text

        await self.repo.add_message(conversation_id, "assistant", "".join(parts))

    # --- managing chats ---

    async def _get_owned(self, user_id: str, conversation_id: str) -> Conversation:
        conversation = await self.repo.get(conversation_id)
        if conversation is None or conversation.user_id != user_id:
            raise ChatNotFoundError(conversation_id)
        return conversation

    async def list_chats(self, user_id: str) -> list[Conversation]:
        return await self.repo.list_for_user(user_id)

    async def get_messages(self, user_id: str, conversation_id: str) -> list[Message]:
        await self._get_owned(user_id, conversation_id)
        return await self.repo.list_messages(conversation_id)

    async def rename_chat(
        self, user_id: str, conversation_id: str, name: str
    ) -> Conversation:
        await self._get_owned(user_id, conversation_id)
        conversation = await self.repo.rename(conversation_id, name)
        if conversation is None:
            raise ChatNotFoundError(conversation_id)
        return conversation

    async def delete_chat(self, user_id: str, conversation_id: str) -> None:
        await self._get_owned(user_id, conversation_id)
        await self.repo.delete(conversation_id)