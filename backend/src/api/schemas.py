from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000
    )

    session_id: str

    mode: Literal[
        "normal",
        "deep",
        "decompose",
        "hyde"
    ] = "normal"

    force_rewrite: bool = False


class SessionResponse(BaseModel):
    session_id: str


class HistoryMessage(BaseModel):
    question: str
    answer: str


class HistoryResponse(BaseModel):
    session_id: str
    history: list[HistoryMessage]