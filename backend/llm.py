from httpx import AsyncClient, Timeout

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3.5:4b"
TIMEOUT = Timeout(10.0, read=60.0)

class OllamaClient:
    def __init__(self, client: AsyncClient, model: str, think: bool, stream=False):
        self.client = client
        self.model = model
        self.stream = stream
        self.think = think

    async def chat(self, messages) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": self.stream,
            "think": self.think,
        }

        response = await self.client.post(OLLAMA_URL, json=payload)
        response.raise_for_status()
        return response.json()["message"]["content"]

# import asyncio
# async def main():
#     async with AsyncClient(timeout=TIMEOUT) as client:
#         my_client = OllamaClient(client=client,
#                                 model="qwen3.5:4b",
#                                 think=False)
#         messages = [{"role": "user", "content": "Hello!"}]
#         print(await my_client.chat(messages))

# asyncio.run(main())