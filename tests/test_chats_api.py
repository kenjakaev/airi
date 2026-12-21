from tests.conftest import FAKE_ANSWER

USER = "user_1"


def send(client, conversation_id, message, user_id=USER):
    response = client.post(
        "/chat",
        json={
            "user_id": user_id,
            "conversation_id": conversation_id,
            "message": message,
        },
    )
    assert response.status_code == 200


def test_list_shows_own_chats_most_recent_first(client):
    send(client, "chat_1", "First question")
    send(client, "chat_2", "Second question")
    send(client, "chat_3", "Not mine", user_id="user_2")

    response = client.get("/chats", params={"user_id": USER})

    assert response.status_code == 200
    assert [c["name"] for c in response.json()] == ["Second question", "First question"]


def test_list_of_a_new_user_is_empty(client):
    response = client.get("/chats", params={"user_id": "nobody"})

    assert response.status_code == 200
    assert response.json() == []


def test_messages_of_a_chat(client):
    send(client, "chat_1", "Hi, Airi!")

    response = client.get("/chats/chat_1/messages", params={"user_id": USER})

    assert response.status_code == 200
    assert response.json() == [
        {"role": "user", "content": "Hi, Airi!"},
        {"role": "assistant", "content": FAKE_ANSWER},
    ]


def test_other_users_chat_gives_404(client):
    send(client, "chat_1", "Secret")

    params = {"user_id": "user_2"}

    assert client.get("/chats/chat_1/messages", params=params).status_code == 404
    assert client.patch("/chats/chat_1", params=params, json={"name": "x"}).status_code == 404
    assert client.delete("/chats/chat_1", params=params).status_code == 404


def test_rename(client):
    send(client, "chat_1", "Hi")

    response = client.patch(
        "/chats/chat_1", params={"user_id": USER}, json={"name": "  My chat  "}
    )

    assert response.status_code == 200
    assert response.json()["name"] == "My chat"


def test_rename_to_empty_name_is_rejected(client):
    send(client, "chat_1", "Hi")

    response = client.patch(
        "/chats/chat_1", params={"user_id": USER}, json={"name": "   "}
    )

    assert response.status_code == 422


def test_delete(client):
    send(client, "chat_1", "Hi")

    response = client.delete("/chats/chat_1", params={"user_id": USER})

    assert response.status_code == 204
    assert client.get("/chats", params={"user_id": USER}).json() == []
    assert (
        client.get("/chats/chat_1/messages", params={"user_id": USER}).status_code
        == 404
    )