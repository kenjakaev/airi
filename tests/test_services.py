from tests.conftest import FAKE_ANSWER


async def test_process_message_saves_both_sides(service, repo):
    answer = await service.process_message("user_1", "chat_1", "Hi, Airi!")

    messages = await repo.list_messages("chat_1")

    assert answer == FAKE_ANSWER
    assert [(m.role, m.content) for m in messages] == [
        ("user", "Hi, Airi!"),
        ("assistant", FAKE_ANSWER),
    ]


async def test_model_receives_whole_history(service, fake_llm):
    await service.process_message("user_1", "chat_1", "Hello!")
    await service.process_message("user_1", "chat_1", "How are you?")

    # second call: user, assistant, user
    assert fake_llm.received[1] == [
        {"role": "user", "content": "Hello!"},
        {"role": "assistant", "content": FAKE_ANSWER},
        {"role": "user", "content": "How are you?"},
    ]


async def test_conversations_are_isolated(service, fake_llm):
    await service.process_message("user_1", "chat_1", "Hello!")
    await service.process_message("user_2", "chat_2", "Hi!")

    # the second conversation's history must not contain the first one's message
    assert fake_llm.received[1] == [{"role": "user", "content": "Hi!"}]


async def test_stream_passes_events_and_saves_only_the_answer(service, repo):
    events = [e async for e in service.process_stream_message("u", "chat_1", "Hi")]

    kinds = {kind for kind, _ in events}
    messages = await repo.list_messages("chat_1")

    assert kinds == {"thinking", "answer"}
    assert [(m.role, m.content) for m in messages] == [
        ("user", "Hi"),
        ("assistant", FAKE_ANSWER),
    ]