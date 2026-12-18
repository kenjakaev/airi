import json

from tests.conftest import FAKE_ANSWER

PAYLOAD = {"user_id": "user_1", "conversation_id": "chat_1", "message": "Hi, Airi!"}


def test_chat_returns_answer(client):
    response = client.post("/chat", json=PAYLOAD)

    assert response.status_code == 200
    assert response.json() == {
        "user_id": "user_1",
        "conversation_id": "chat_1",
        "response": FAKE_ANSWER,
    }


def test_chat_without_message_is_rejected(client):
    response = client.post("/chat", json={"user_id": "u", "conversation_id": "c"})

    assert response.status_code == 422


def test_stream_sends_thinking_and_answer(client):
    response = client.post("/chat/stream", json=PAYLOAD)

    events = [json.loads(line) for line in response.text.splitlines() if line]
    answer = "".join(e["content"] for e in events if e["type"] == "answer")

    assert response.status_code == 200
    assert events[0]["type"] == "thinking"
    assert answer == FAKE_ANSWER