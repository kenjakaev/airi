# Imports
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from httpx import AsyncClient

from backend.database import create_engine, create_session_factory
from backend.llm import TIMEOUT, OllamaClient
from backend.models import Base
from backend.repositories import ConversationRepository
from backend.routers import chat
from backend.services import ChatService


# Lifespan (startup / shutdown)
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic
    engine = create_engine("sqlite+aiosqlite:///airi.db")
    app.state.session_factory = create_session_factory(engine)
    repo = ConversationRepository(app.state.session_factory)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncClient(timeout=TIMEOUT) as client:
        llm = OllamaClient(client=client, model="qwen3.5:4b", think=False)

        app.state.chat_service = ChatService(llm, repo)
        yield

    await engine.dispose()


# Application instance
app = FastAPI(
    title="Airi API",
    description="Backend for Airi AI Companion",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(chat.router)


@app.get("/")
async def root():
    return {"message": "Airi API is running"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


app.mount(
    "/ui",
    StaticFiles(
        directory=Path(__file__).resolve().parent.parent / "frontend",
        html=True,
    ),
    name="frontend",
)
