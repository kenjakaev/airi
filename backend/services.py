from backend.llm import OllamaClient
from backend.repositories import ConversationRepository


class ChatService:
    def __init__(self, llm: OllamaClient, repo: ConversationRepository):
        self.conversations = {}
        self.llm = llm
        self.repo = repo

    async def process_message(self, user_id, conversation_id, message):
        await self.repo.get_or_create(conversation_id, user_id)
        await self.repo.add_message(conversation_id, "user", message)

        messages = await self.repo.list_messages(conversation_id)
        history = [{"role": m.role, "content": m.content} for m in messages]

        answer = await self.llm.chat(history)
        await self.repo.add_comment(conversation_id, "assistant", answer)
        return answer

    async def process_stream_message(self, user_id, conversation_id, message):
        await self.repo.get_or_create(conversation_id, user_id)
        await self.repo.add_message(conversation_id, "user", message)

        messages = await self.repo.list_messages(conversation_id)
        history = [{"role": m.role, "content": m.content} for m in messages]

        parts = []
        async for kind, line in self.llm.stream_chat(history):
            if kind == "answer":
                parts.append(line)
            yield kind, line

        await self.repo.add_message(conversation_id, "assistant", "".join(parts))
