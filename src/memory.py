
from collections import deque
from dataclasses import dataclass


@dataclass
class ConversationTurn:

    question: str
    answer: str


class ConversationMemory:

    def __init__(self, max_turns: int = 5):

        self.history = deque(maxlen=max_turns)

    def add_turn(
        self,
        question: str,
        answer: str
    ):

        turn = ConversationTurn(
            question=question,
            answer=answer
        )

        self.history.append(turn)

    def get_history(self) -> list[ConversationTurn]:

        return list(self.history)

    def format_history(self) -> str:

        messages = []

        for turn in self.history:

            messages.append(
                f"User: {turn.question}"
            )

            messages.append(
                f"Assistant: {turn.answer}"
            )

        return "\n".join(messages)

    def is_empty(self) -> bool:

        return len(self.history) == 0

    def clear(self):

        self.history.clear()

    def count(self) -> int:

        return len(self.history)
