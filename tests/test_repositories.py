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


async def test_list_for_user_is_own_chats_most_recent_first(repo):
    await repo.get_or_create("a", "user_1")
    await repo.get_or_create("b", "user_1")
    await repo.get_or_create("other", "user_2")
    await repo.add_message("a", "user", "x")
    await repo.add_message("b", "user", "y")
    await repo.add_message("a", "assistant", "z")  # "a" was active last
    await repo.add_message("other", "user", "w")

    chats = await repo.list_for_user("user_1")

    assert [c.id for c in chats] == ["a", "b"]


async def test_name_is_set_only_when_created(repo):
    await repo.get_or_create("chat_1", "user_1", "First title")
    await repo.get_or_create("chat_1", "user_1", "Ignored title")

    conversation = await repo.get("chat_1")

    assert conversation.name == "First title"


async def test_rename(repo):
    await repo.get_or_create("chat_1", "user_1", "Old")

    updated = await repo.rename("chat_1", "New")

    assert updated.name == "New"
    assert (await repo.get("chat_1")).name == "New"
    assert await repo.rename("missing", "x") is None


async def test_delete_removes_chat_and_its_messages(repo):
    await repo.get_or_create("chat_1", "user_1")
    await repo.add_message("chat_1", "user", "hello")

    await repo.delete("chat_1")

    assert await repo.get("chat_1") is None
    assert await repo.list_messages("chat_1") == []