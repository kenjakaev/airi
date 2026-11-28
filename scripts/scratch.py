import asyncio
import json

from httpx import (
    AsyncClient,
    ConnectError,
    HTTPError,
    ReadTimeout,
    Timeout,
)

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3.5:4b"
timeout = Timeout(10.0, read=60.0)

HEADERS = {
    "thinking": "[THINKING]",
    "answer": "--- FINAL ANSWER ---",
}

async def stream_chat(client, messages, model=MODEL, think=True):
    payload = {
        "model": model,
        "messages": messages,
        "stream": True,
        "think": think,
    }
    try:
        async with client.stream("POST", OLLAMA_URL, json=payload) as response:
            if response.is_error:
                body = await response.aread()
                text = body.decode(errors="replace")
                yield "error", f"Ollama returned {response.status_code}: {text}"
                return
            async for line in response.aiter_lines():
                if not line.strip():
                    continue

                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if "error" in data:
                    yield "error", str(data["error"])
                    return

                message = data.get("message", [])
                thinking = message.get("thinking", [])
                content = message.get("content", [])

                if thinking:
                    yield "thinking", thinking
                if content:
                    yield "answer", content

                if data.get("done"):
                    yield "done", data

    except ConnectError:
        yield "error", "Cannot connect to Ollama. Is it running?"
    except ReadTimeout:
        yield "error", "Ollama took too long to respond."
    except HTTPError as e:
        yield "error", f"HTTP error: {e}"
    
async def main():
    messages = [{"role": "user", "content": "Hello!"}]
    async with AsyncClient(timeout=timeout) as client:
        current_kind = None

        async for kind, payload in stream_chat(client, messages):
            if kind == "error":
                print(f"\n[ERROR] {payload}")
                break

            if kind == "done":
                print()
                break

            if kind != current_kind:
                if current_kind is not None:
                    print("\n")
                print(HEADERS[kind])
                current_kind = kind

            print(payload, end="", flush=True)
            
asyncio.run(main())