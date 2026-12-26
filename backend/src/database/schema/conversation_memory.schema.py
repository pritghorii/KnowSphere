
from sqlalchemy import select

from backend.database.connection import SessionLocal
from backend.src.database.models.models import ChatMessage

from src.memory import (
    ConversationMemory,
    ConversationTurn
)


class DatabaseConversationMemory(ConversationMemory):

    def __init__(
        self,
        session_id: str,
        max_turns: int = 5
    ):

        self.session_id = session_id
        self.max_turns = max_turns

    def add_turn(
        self,
        question: str,
        answer: str
    ):

        with SessionLocal.begin() as db:

            message = ChatMessage(
                session_id=self.session_id,
                question=question,
                answer=answer
            )

            db.add(message)

    def get_history(self) -> list[ConversationTurn]:

        with SessionLocal() as db:

            statement = (
                select(ChatMessage)
                .where(
                    ChatMessage.session_id
                    == self.session_id
                )
                .order_by(ChatMessage.id.desc())
                .limit(self.max_turns)
            )

            messages = db.scalars(statement).all()

            return [
                ConversationTurn(
                    question=message.question,
                    answer=message.answer
                )
                for message in reversed(messages)
            ]

    def format_history(self) -> str:

        lines = []

        for turn in self.get_history():

            lines.append(
                f"User: {turn.question}"
            )

            lines.append(
                f"Assistant: {turn.answer}"
            )

        return "\n".join(lines)

    def is_empty(self) -> bool:

        return len(self.get_history()) == 0

    def count(self) -> int:

        return len(self.get_history())

    def clear(self):

        from sqlalchemy import delete

        with SessionLocal.begin() as db:

            db.execute(
                delete(ChatMessage).where(
                    ChatMessage.session_id
                    == self.session_id
                )
            )
