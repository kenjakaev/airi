import pytest

from backend.services import ChatNotFoundError, make_title


def test_make_title_keeps_short_text_on_one_line():
    assert make_title("  Hello\n  there ") == "Hello there"


def test_make_title_truncates_long_text():
    assert make_title("x" * 100) == "x" * 40 + "…"


def test_make_title_of_empty_text_is_none():
    assert make_title("   ") is None


async def test_chat_is_titled_by_its_first_message_only(service):
    await service.process_message("user_1", "chat_1", "Hello there")
    await service.process_message("user_1", "chat_1", "Something else")

    chats = await service.list_chats("user_1")

    assert [c.name for c in chats] == ["Hello there"]


async def test_messages_of_a_chat(service):
    await service.process_message("user_1", "chat_1", "Hi")

    messages = await service.get_messages("user_1", "chat_1")

    assert [m.role for m in messages] == ["user", "assistant"]


async def test_other_users_chat_is_not_found(service):
    await service.process_message("user_1", "chat_1", "Hi")

    with pytest.raises(ChatNotFoundError):
        await service.get_messages("user_2", "chat_1")
    with pytest.raises(ChatNotFoundError):
        await service.rename_chat("user_2", "chat_1", "Mine now")
    with pytest.raises(ChatNotFoundError):
        await service.delete_chat("user_2", "chat_1")


async def test_missing_chat_is_not_found(service):
    with pytest.raises(ChatNotFoundError):
        await service.get_messages("user_1", "missing")