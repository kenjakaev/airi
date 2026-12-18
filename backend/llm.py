import json
from collections.abc import AsyncIterator
from typing import Protocol

from httpx import AsyncClient, Timeout

TIMEOUT = Timeout(10.0, read=60.0)
CHAT_PATH = "/api/chat"


class LLMClient(Protocol):
    """Anything that can answer a chat history. OllamaClient is one such thing,
    the fake model in the tests is another."""

    async def chat(self, messages: list[dict[str, str]]) -> str: ...

    def stream_chat(
        self, messages: list[dict[str, str]]
    ) -> AsyncIterator[tuple[str, str]]: ...


class OllamaClient:
    def __init__(self, client: AsyncClient, model: str, think: bool) -> None:
        # `client` must be created with base_url=<ollama url>
        self.client = client
        self.model = model
        self.think = think

    async def chat(self, messages: list[dict[str, str]]) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "think": self.think,
        }

        response = await self.client.post(CHAT_PATH, json=payload)
        response.raise_for_status()
        return response.json()["message"]["content"]

    async def stream_chat(
        self, messages: list[dict[str, str]]
    ) -> AsyncIterator[tuple[str, str]]:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "think": self.think,
        }

        async with self.client.stream("POST", CHAT_PATH, json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.strip():
                    continue
                data = json.loads(line)

                message = data.get("message", {})
                thinking = message.get("thinking", "")
                content = message.get("content", "")

                if thinking:
                    yield "thinking", thinking
                if content:
                    yield "answer", content