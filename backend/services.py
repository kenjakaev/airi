from collections.abc import AsyncIterator

from backend.llm import LLMClient
from backend.repositories import ConversationRepository


class ChatService:
    def __init__(self, llm: LLMClient, repo: ConversationRepository) -> None:
        self.llm = llm
        self.repo = repo

    async def _start_turn(
        self, user_id: str, conversation_id: str, message: str
    ) -> list[dict[str, str]]:
        """Save the user's message and return the whole history in Ollama's format."""
        await self.repo.get_or_create(conversation_id, user_id)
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