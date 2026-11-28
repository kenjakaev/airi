from fastapi.testclient import TestClient

from backend.main import app

payload = {"user_id": "user_1", 
           "conversation_id": "chat_1", 
           "message": "Hi, Airi!"}

def test_chat():
    with TestClient(app) as client:
        response = client.post("/chat", json=payload)

    assert response.status_code == 200
    assert response.json()["response"] == "Hello! I'm Airi."