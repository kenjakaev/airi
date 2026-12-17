from sqlalchemy import select

from backend.models import Conversation, Message


class ConversationRepository:
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    async def get_or_create(self, conversation_id: str, user_id: str) -> Conversation:
        async with self._session_factory() as session:
            conversation = await session.get(Conversation, conversation_id)
            if conversation is None:
                conversation = Conversation(id=conversation_id, user_id=user_id)
                session.add(conversation)
                await session.commit()
            return conversation

    async def add_message(self, conversation_id: str, role: str, content: str) -> None:
        async with self._session_factory() as session:
            session.add(
                Message(conversation_id=conversation_id, role=role, content=content)
            )
            await session.commit()

    async def list_messages(self, conversation_id: str) -> list[Message]:
        async with self._session_factory() as session:
            result = await session.scalars(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.id)
            )
            return list(result)
