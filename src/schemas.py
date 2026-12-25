
from pydantic import BaseModel, Field


class Source(BaseModel):

    reference: int
    file_name: str
    content: str

    retrieval_score: float
    rerank_score: float | None = None

    matched_questions: list[str] = Field(
        default_factory=list
    )


class RAGResponse(BaseModel):

    question: str
    standalone_question: str
    transformed_query: str

    answer: str
    mode: str

    sources: list[Source] = Field(
        default_factory=list
    )

    search_queries: list[str] = Field(
        default_factory=list
    )

    latency: float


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
