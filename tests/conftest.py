from collections.abc import AsyncIterator

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.database import create_engine, create_session_factory
from backend.main import create_app
from backend.models import Base
from backend.repositories import ConversationRepository
from backend.services import ChatService

FAKE_ANSWER = "Hello! I'm Airi."


class FakeLLM:
    """The one fake model for all tests: always answers FAKE_ANSWER and
    remembers every history it was asked about."""

    def __init__(self, answer: str = FAKE_ANSWER) -> None:
        self.answer = answer
        self.received: list[list[dict[str, str]]] = []

    async def chat(self, messages: list[dict[str, str]]) -> str:
        self.received.append(list(messages))
        return self.answer

    async def stream_chat(
        self, messages: list[dict[str, str]]
    ) -> AsyncIterator[tuple[str, str]]:
        self.received.append(list(messages))
        yield "thinking", "Let me think."
        words = self.answer.split(" ")
        for i, word in enumerate(words):
            yield "answer", word + (" " if i < len(words) - 1 else "")


@pytest.fixture
def fake_llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
async def repo(tmp_path):
    engine = create_engine(f"sqlite+aiosqlite:///{tmp_path / 'repo.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield ConversationRepository(create_session_factory(engine))
    await engine.dispose()


@pytest.fixture
def service(fake_llm, repo) -> ChatService:
    return ChatService(fake_llm, repo)


@pytest.fixture
def client(tmp_path, fake_llm):
    settings = Settings(database_url=f"sqlite+aiosqlite:///{tmp_path / 'api.db'}")
    app = create_app(settings, llm=fake_llm)
    with TestClient(app) as test_client:
        yield test_client