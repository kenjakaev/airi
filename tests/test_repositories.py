async def test_get_or_create_returns_same_conversation(repo):
    first = await repo.get_or_create("chat_1", "user_1")
    second = await repo.get_or_create("chat_1", "user_1")

    assert first.id == second.id == "chat_1"
    assert second.user_id == "user_1"


async def test_messages_come_back_in_order(repo):
    await repo.get_or_create("chat_1", "user_1")
    await repo.add_message("chat_1", "user", "first")
    await repo.add_message("chat_1", "assistant", "second")
    await repo.add_message("chat_1", "user", "third")

    messages = await repo.list_messages("chat_1")

    assert [m.content for m in messages] == ["first", "second", "third"]
    assert [m.role for m in messages] == ["user", "assistant", "user"]


async def test_conversations_do_not_mix(repo):
    await repo.get_or_create("chat_1", "user_1")
    await repo.get_or_create("chat_2", "user_1")
    await repo.add_message("chat_1", "user", "for chat 1")
    await repo.add_message("chat_2", "user", "for chat 2")

    messages = await repo.list_messages("chat_1")

    assert [m.content for m in messages] == ["for chat 1"]


async def test_unknown_conversation_has_no_messages(repo):
    assert await repo.list_messages("missing") == []