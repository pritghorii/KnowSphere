
from uuid import uuid4

from sqlalchemy import select, func

from backend.database.connection import SessionLocal
from backend.src.database.models.models import ChatSession
from backend.database.schema.conversation_memory import DatabaseConversationMemory


class SessionManager:

    def __init__(self, max_sessions: int = 100):
        self.max_sessions = max_sessions

    def create_session(self, user_id: str) -> str:

        with SessionLocal.begin() as db:

            count = db.scalar(
                select(func.count())
                .select_from(ChatSession)
                .where(ChatSession.user_id == user_id)
            )

            if count >= self.max_sessions:
                raise RuntimeError("Session limit reached.")

            session_id = str(uuid4())

            session = ChatSession(
                id=session_id,
                user_id=user_id
            )

            db.add(session)

        return session_id

    def get_session(
        self,
        session_id: str,
        user_id: str
    ) -> DatabaseConversationMemory | None:

        with SessionLocal() as db:

            statement = select(ChatSession).where(
                ChatSession.id == session_id,
                ChatSession.user_id == user_id
            )

            session = db.scalar(statement)

            if session is None:
                return None

        return DatabaseConversationMemory(
            session_id=session_id,
            max_turns=5
        )

    def delete_session(
        self,
        session_id: str,
        user_id: str
    ) -> bool:

        with SessionLocal.begin() as db:

            statement = select(ChatSession).where(
                ChatSession.id == session_id,
                ChatSession.user_id == user_id
            )

            session = db.scalar(statement)

            if session is None:
                return False

            db.delete(session)

        return True

    def count(self, user_id: str) -> int:

        with SessionLocal() as db:

            return db.scalar(
                select(func.count())
                .select_from(ChatSession)
                .where(ChatSession.user_id == user_id)
            )

    def list_sessions(self, user_id: str):

        with SessionLocal() as db:

            statement = (
                select(ChatSession)
                .where(ChatSession.user_id == user_id)
                .order_by(ChatSession.created_at.desc())
            )

            return list(db.scalars(statement).all())
