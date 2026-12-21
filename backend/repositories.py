from sqlalchemy import delete, func, select

from backend.models import Conversation, Message


class ConversationRepository:
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    async def get(self, conversation_id: str) -> Conversation | None:
        async with self._session_factory() as session:
            return await session.get(Conversation, conversation_id)

    async def get_or_create(
        self, conversation_id: str, user_id: str, name: str | None = None
    ) -> Conversation:
        """`name` is used only when the conversation is created."""
        async with self._session_factory() as session:
            conversation = await session.get(Conversation, conversation_id)
            if conversation is None:
                conversation = Conversation(
                    id=conversation_id, user_id=user_id, name=name
                )
                session.add(conversation)
                await session.commit()
            return conversation

    async def list_for_user(self, user_id: str) -> list[Conversation]:
        """The user's conversations, the most recently active first."""
        last_message_id = (
            select(func.max(Message.id))
            .where(Message.conversation_id == Conversation.id)
            .correlate(Conversation)
            .scalar_subquery()
        )
        async with self._session_factory() as session:
            result = await session.scalars(
                select(Conversation)
                .where(Conversation.user_id == user_id)
                .order_by(last_message_id.desc().nulls_last())
            )
            return list(result)

    async def rename(self, conversation_id: str, name: str) -> Conversation | None:
        async with self._session_factory() as session:
            conversation = await session.get(Conversation, conversation_id)
            if conversation is None:
                return None
            conversation.name = name
            await session.commit()
            return conversation

    async def delete(self, conversation_id: str) -> None:
        async with self._session_factory() as session:
            # messages first: they point at the conversation
            await session.execute(
                delete(Message).where(Message.conversation_id == conversation_id)
            )
            await session.execute(
                delete(Conversation).where(Conversation.id == conversation_id)
            )
            await session.commit()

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