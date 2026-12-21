# Imports
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from httpx import AsyncClient

from backend.config import Settings
from backend.database import create_engine, create_session_factory
from backend.llm import TIMEOUT, LLMClient, OllamaClient
from backend.models import Base
from backend.repositories import ConversationRepository
from backend.routers import chat, chats
from backend.services import ChatNotFoundError, ChatService

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


def create_app(
    settings: Settings | None = None, llm: LLMClient | None = None
) -> FastAPI:
    """Build the application.

    settings: where the database and Ollama live (defaults to Settings()).
    llm: a ready model client. Tests pass a fake one here; in normal
         operation it stays None and a real OllamaClient is created.
    """
    settings = settings or Settings()

    # Lifespan (startup / shutdown)
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Startup logic
        engine = create_engine(settings.database_url)
        repo = ConversationRepository(create_session_factory(engine))
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async with AsyncClient(
            base_url=settings.ollama_url, timeout=TIMEOUT
        ) as http_client:
            model = llm or OllamaClient(
                http_client, settings.llm_model, settings.think
            )
            app.state.chat_service = ChatService(model, repo)
            yield

        # Shutdown logic
        await engine.dispose()

    app = FastAPI(
        title="Airi API",
        description="Backend for Airi AI Companion",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.include_router(chat.router)
    app.include_router(chats.router)

    @app.exception_handler(ChatNotFoundError)
    async def chat_not_found(request: Request, exc: ChatNotFoundError):
        # 404 both for "no such chat" and "not your chat": don't reveal which
        return JSONResponse(status_code=404, content={"detail": "Chat not found"})

    @app.get("/")
    async def root():
        return {"message": "Airi API is running"}

    @app.get("/health")
    async def health_check():
        return {"status": "healthy"}

    app.mount("/ui", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
    return app


app = create_app()