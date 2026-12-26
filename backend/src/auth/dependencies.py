from dataclasses import dataclass
from datetime import datetime, timezone

import jwt

from fastapi import (
    Depends,
    HTTPException,
    Request,
    status
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.connection import SessionLocal
from backend.src.database.models.models import User, AuthSession
from backend.src.auth.security import decode_access_token


security = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthContext:

    user: User
    session_id: str


def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


def unauthorized():

    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired credentials",
        headers={"WWW-Authenticate": "Bearer"}
    )


def get_auth_context(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(
        security
    ),
    db: Session = Depends(get_db)
) -> AuthContext:

    if credentials is None:
        raise unauthorized()

    try:

        payload = decode_access_token(
            credentials.credentials
        )

        user_id = payload["sub"]
        session_id = payload["sid"]

    except (jwt.InvalidTokenError, KeyError):
        raise unauthorized()

    now = datetime.now(timezone.utc)

    statement = (
        select(User, AuthSession)
        .join(
            AuthSession,
            AuthSession.user_id == User.id
        )
        .where(
            User.id == user_id,
            User.is_active.is_(True),
            AuthSession.id == session_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > now
        )
    )

    result = db.execute(
        statement
    ).one_or_none()

    if result is None:
        raise unauthorized()

    user, auth_session = result

    request.state.audit_user_id = user.id

    return AuthContext(
        user=user,
        session_id=auth_session.id
    )


def get_current_user(
    context: AuthContext = Depends(get_auth_context)
) -> User:

    return context.user