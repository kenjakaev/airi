from backend.llm import OllamaClient


class ChatService:
    def __init__(self, llm: OllamaClient):
        self.conversations = {}
        self.llm = llm

    def get_history(self, user_id, conversation_id):
        return self.conversations.setdefault(
            (user_id, conversation_id), []
        )

    async def process_message(self, user_id, conversation_id, message):
        history = self.get_history(user_id, conversation_id)
        
        history.append({"role": "user", "content": message})
        
        answer = await self.llm.chat(history)
        
        history.append({"role": "assistant", "content": answer})
        
        return answer