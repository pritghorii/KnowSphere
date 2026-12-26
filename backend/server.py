
import json
import traceback
from contextlib import asynccontextmanager
from threading import Lock

from fastapi import (
    FastAPI,
    HTTPException,
    Request,
    Depends
)
from api.audit_middleware import AuditMiddleware
from api.audit_routes import router as audit_router
from fastapi.responses import StreamingResponse

from src.pipeline import RAGPipeline
from src.schemas import RAGResponse
from src.document_manager import DocumentManager

from backend.src.database.models.models import User
from backend.database.document_repository import DocumentRepository

from backend.src.auth.dependencies import get_current_user

from backend.src.api.schemas import (
    ChatRequest,
    SessionResponse,
    HistoryResponse,
    HistoryMessage
)

from backend.src.api.session_manager import SessionManager

from backend.src.api.document_routes import router as document_router
from api.auth_routes import router as auth_router
from api.admin_routes import router as admin_router

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("Starting KnowSphere backend...")

    pipeline = RAGPipeline()

    try:

        app.state.pipeline = pipeline
        app.state.session_manager = SessionManager()
        app.state.request_lock = Lock()
        app.state.document_manager = DocumentManager(pipeline)
        app.state.document_repository = DocumentRepository()

        print("KnowSphere backend ready.")

        yield

    finally:

        pipeline.close()

        print("KnowSphere backend stopped.")


app = FastAPI(
    title="KnowSphere API",
    description="Intelligent Enterprise Knowledge Assistant",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(document_router)
app.include_router(audit_router)
app.add_middleware(AuditMiddleware)


@app.get("/")
def root():

    return {
        "name": "KnowSphere",
        "version": "1.0.0",
        "documentation": "/docs"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


@app.post(
    "/api/sessions",
    response_model=SessionResponse,
    status_code=201
)
def create_session(
    request: Request,
    current_user: User = Depends(get_current_user)
):

    manager = request.app.state.session_manager

    with request.app.state.request_lock:

        try:

            session_id = manager.create_session(
                current_user.id
            )

        except RuntimeError:

            raise HTTPException(
                status_code=503,
                detail="Session limit reached."
            )

    return SessionResponse(
        session_id=session_id
    )


@app.get("/api/sessions")
def list_sessions(
    request: Request,
    current_user: User = Depends(get_current_user)
):

    manager = request.app.state.session_manager

    with request.app.state.request_lock:

        sessions = manager.list_sessions(
            current_user.id
        )

        return [
            {
                "session_id": session.id,
                "created_at": session.created_at.isoformat()
            }
            for session in sessions
        ]


@app.post(
    "/api/chat",
    response_model=RAGResponse
)
def chat(
    body: ChatRequest,
    request: Request,
    current_user: User = Depends(get_current_user)
):

    pipeline = request.app.state.pipeline
    manager = request.app.state.session_manager
    repository = request.app.state.document_repository

    if not body.question.strip():

        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    with request.app.state.request_lock:

        memory = manager.get_session(
            body.session_id,
            current_user.id
        )

        if memory is None:

            raise HTTPException(
                status_code=404,
                detail="Session not found."
            )

        allowed_document_ids = repository.indexed_ids(
            current_user.id
        )

        try:

            return pipeline.ask(
                question=body.question,
                mode=body.mode,
                memory=memory,
                force_rewrite=body.force_rewrite,
                allowed_document_ids=allowed_document_ids
            )

        except Exception:

            traceback.print_exc()

            raise HTTPException(
                status_code=500,
                detail="Unable to process the question."
            )


def format_sse(event: str, data: dict) -> str:

    return (
        f"event: {event}\n"
        f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
    )


@app.post("/api/chat/stream")
def stream_chat(
    body: ChatRequest,
    request: Request,
    current_user: User = Depends(get_current_user)
):

    pipeline = request.app.state.pipeline
    manager = request.app.state.session_manager
    repository = request.app.state.document_repository
    lock = request.app.state.request_lock

    user_id = current_user.id

    if not body.question.strip():

        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    with lock:

        if manager.get_session(
            body.session_id,
            user_id
        ) is None:

            raise HTTPException(
                status_code=404,
                detail="Session not found."
            )

    def event_generator():

        with lock:

            stream = None

            try:

                memory = manager.get_session(
                    body.session_id,
                    user_id
                )

                if memory is None:

                    yield format_sse(
                        "error",
                        {"message": "Session not found."}
                    )

                    return

                allowed_document_ids = repository.indexed_ids(
                    user_id
                )

                stream = pipeline.stream_ask(
                    question=body.question,
                    mode=body.mode,
                    memory=memory,
                    force_rewrite=body.force_rewrite,
                    allowed_document_ids=allowed_document_ids
                )

                for event in stream:

                    yield format_sse(
                        event["event"],
                        event["data"]
                    )

            except Exception:

                traceback.print_exc()

                yield format_sse(
                    "error",
                    {
                        "message": "Unable to complete the response."
                    }
                )

            finally:

                if stream is not None:
                    stream.close()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


@app.get(
    "/api/sessions/{session_id}/history",
    response_model=HistoryResponse
)
def get_history(
    session_id: str,
    request: Request,
    current_user: User = Depends(get_current_user)
):

    manager = request.app.state.session_manager

    with request.app.state.request_lock:

        memory = manager.get_session(
            session_id,
            current_user.id
        )

        if memory is None:

            raise HTTPException(
                status_code=404,
                detail="Session not found."
            )

        history = [
            HistoryMessage(
                question=turn.question,
                answer=turn.answer
            )
            for turn in memory.get_history()
        ]

    return HistoryResponse(
        session_id=session_id,
        history=history
    )


@app.delete("/api/sessions/{session_id}")
def delete_session(
    session_id: str,
    request: Request,
    current_user: User = Depends(get_current_user)
):

    manager = request.app.state.session_manager

    with request.app.state.request_lock:

        deleted = manager.delete_session(
            session_id,
            current_user.id
        )

    if not deleted:

        raise HTTPException(
            status_code=404,
            detail="Session not found."
        )

    return {
        "message": "Session deleted."
    }
