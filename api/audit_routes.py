from datetime import (
    date,
    datetime,
    timedelta,
    timezone
)

from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Query,
    Response
)

from pydantic import BaseModel, ConfigDict

from sqlalchemy import (
    select,
    func,
    cast,
    Date
)

from sqlalchemy.orm import Session

from database.models import (
    User,
    DocumentRecord,
    ChatSession,
    ChatMessage
)

from database.audit_models import AuditLog

from auth.dependencies import get_db
from auth.permissions import require_admin


router = APIRouter(
    prefix="/api/admin",
    tags=["Audit and Analytics"]
)


class AuditLogResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str | None
    target_user_id: str | None
    method: str
    endpoint: str
    status_code: int | None
    duration_ms: int
    response_completed: bool
    created_at: datetime


class DailyActivity(BaseModel):

    date: date
    requests: int
    http_errors: int


class AnalyticsResponse(BaseModel):

    period_days: int
    total_users: int
    active_accounts: int
    total_documents: int
    total_chat_sessions: int
    total_requests: int
    chat_requests: int
    saved_chat_turns: int
    login_successes: int
    login_rejections: int
    http_errors: int
    incomplete_responses: int
    average_response_time_ms: float | None
    daily_activity: list[DailyActivity]


@router.get(
    "/audit-logs",
    response_model=list[AuditLogResponse]
)
def get_audit_logs(
    response: Response,
    user_id: UUID | None = None,
    status_code: int | None = Query(
        None,
        ge=100,
        le=599
    ),
    days: int = Query(7, ge=1, le=90),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):

    response.headers["Cache-Control"] = "no-store"

    start_date = (
        datetime.now(timezone.utc)
        - timedelta(days=days)
    )

    statement = select(AuditLog).where(
        AuditLog.created_at >= start_date
    )

    if user_id is not None:

        statement = statement.where(
            AuditLog.user_id == str(user_id)
        )

    if status_code is not None:

        statement = statement.where(
            AuditLog.status_code == status_code
        )

    statement = (
        statement
        .order_by(
            AuditLog.created_at.desc(),
            AuditLog.id
        )
        .offset(offset)
        .limit(limit)
    )

    return list(
        db.scalars(statement).all()
    )


@router.get(
    "/analytics",
    response_model=AnalyticsResponse
)
def get_analytics(
    response: Response,
    days: int = Query(7, ge=1, le=90),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):

    response.headers["Cache-Control"] = "no-store"

    start_date = (
        datetime.now(timezone.utc)
        - timedelta(days=days)
    )

    total_users = db.scalar(
        select(func.count()).select_from(User)
    )

    active_accounts = db.scalar(
        select(func.count())
        .select_from(User)
        .where(User.is_active.is_(True))
    )

    total_documents = db.scalar(
        select(func.count())
        .select_from(DocumentRecord)
    )

    total_chat_sessions = db.scalar(
        select(func.count())
        .select_from(ChatSession)
    )

    saved_chat_turns = db.scalar(
        select(func.count())
        .select_from(ChatMessage)
        .where(
            ChatMessage.created_at >= start_date
        )
    )

    metrics = db.execute(
        select(

            func.count(AuditLog.id).label(
                "total_requests"
            ),

            func.count(AuditLog.id).filter(
                AuditLog.method == "POST",
                AuditLog.endpoint.in_(
                    [
                        "/api/chat",
                        "/api/chat/stream"
                    ]
                )
            ).label("chat_requests"),

            func.count(AuditLog.id).filter(
                AuditLog.method == "POST",
                AuditLog.endpoint == "/api/auth/login",
                AuditLog.status_code == 200
            ).label("login_successes"),

            func.count(AuditLog.id).filter(
                AuditLog.method == "POST",
                AuditLog.endpoint == "/api/auth/login",
                AuditLog.status_code.in_([401, 429])
            ).label("login_rejections"),

            func.count(AuditLog.id).filter(
                AuditLog.status_code >= 400
            ).label("http_errors"),

            func.count(AuditLog.id).filter(
                AuditLog.response_completed.is_(False)
            ).label("incomplete_responses"),

            func.avg(AuditLog.duration_ms).filter(
                AuditLog.response_completed.is_(True)
            ).label("average_response_time_ms")

        ).where(
            AuditLog.created_at >= start_date
        )

    ).one()

    activity_date = cast(
        func.timezone(
            "UTC",
            AuditLog.created_at
        ),
        Date
    )

    daily_activity = db.execute(

        select(
            activity_date.label("date"),

            func.count(
                AuditLog.id
            ).label("requests"),

            func.count(AuditLog.id).filter(
                AuditLog.status_code >= 400
            ).label("http_errors")
        )

        .where(
            AuditLog.created_at >= start_date
        )

        .group_by(activity_date)
        .order_by(activity_date)

    ).all()

    average_response_time = (
        round(
            float(metrics.average_response_time_ms),
            2
        )
        if metrics.average_response_time_ms is not None
        else None
    )

    return AnalyticsResponse(

        period_days=days,

        total_users=total_users or 0,

        active_accounts=active_accounts or 0,

        total_documents=total_documents or 0,

        total_chat_sessions=total_chat_sessions or 0,

        saved_chat_turns=saved_chat_turns or 0,

        total_requests=metrics.total_requests,

        chat_requests=metrics.chat_requests,

        login_successes=metrics.login_successes,

        login_rejections=metrics.login_rejections,

        http_errors=metrics.http_errors,

        incomplete_responses=metrics.incomplete_responses,

        average_response_time_ms=average_response_time,

        daily_activity=[
            DailyActivity(
                date=row.date,
                requests=row.requests,
                http_errors=row.http_errors
            )
            for row in daily_activity
        ]
    )
