import json
from collections.abc import AsyncIterator

from httpx import AsyncClient, Timeout

OLLAMA_URL = "http://localhost:11434/api/chat"
TIMEOUT = Timeout(10.0, read=60.0)


class OllamaClient:
    def __init__(self, client: AsyncClient, model: str, think: bool):
        self.client = client
        self.model = model
        self.think = think

    async def chat(self, messages) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "think": self.think,
        }

        response = await self.client.post(OLLAMA_URL, json=payload)
        response.raise_for_status()
        return response.json()["message"]["content"]

    async def stream_chat(self, messages) -> AsyncIterator[tuple[str, str]]:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "think": self.think,
        }

        async with self.client.stream("POST", OLLAMA_URL, json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.strip():
                    continue
                data = json.loads(line)

                message = data.get("message", {})
                thinking = message.get("thinking", {})
                content = message.get("content", {})

                if thinking:
                    yield "thinking", thinking
                if content:
                    yield "answer", content
