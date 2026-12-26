from datetime import datetime, timezone

from fastapi import HTTPException

from sqlalchemy import select, update, text
from sqlalchemy.orm import Session

from backend.src.database.models.models import User, AuthSession
from backend.src.auth.dependencies import AuthContext


def acquire_admin_lock(db: Session):

    db.execute(
        text(
            "SELECT pg_advisory_xact_lock(724163901)"
        )
    )


def revoke_user_sessions(
    db: Session,
    user_id: str
):

    statement = (
        update(AuthSession)
        .where(
            AuthSession.user_id == user_id,
            AuthSession.revoked_at.is_(None)
        )
        .values(
            revoked_at=datetime.now(timezone.utc)
        )
    )

    db.execute(statement)


class AdminService:

    def __init__(self, db: Session):
        self.db = db

    def get_users(
        self,
        offset: int = 0,
        limit: int = 50
    ) -> list[User]:

        statement = (
            select(User)
            .order_by(
                User.created_at.desc(),
                User.id
            )
            .offset(offset)
            .limit(limit)
        )

        return list(
            self.db.scalars(statement).all()
        )

    def get_user(
        self,
        user_id: str
    ) -> User:

        user = self.db.get(User, user_id)

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        return user

    def update_user(
        self,
        context: AuthContext,
        user_id: str,
        role: str | None = None,
        is_active: bool | None = None
    ) -> User:

        acquire_admin_lock(self.db)

        actor = self.db.execute(
            select(User)
            .where(
                User.id == context.user.id
            )
            .with_for_update()
            .execution_options(
                populate_existing=True
            )
        ).scalar_one_or_none()

        if (
            actor is None
            or actor.role != "admin"
            or not actor.is_active
        ):
            raise HTTPException(
                status_code=403,
                detail="Administrator permission required"
            )

        active_session = self.db.execute(
            select(AuthSession)
            .where(
                AuthSession.id == context.session_id,
                AuthSession.user_id == actor.id,
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at >
                datetime.now(timezone.utc)
            )
            .with_for_update()
        ).scalar_one_or_none()

        if active_session is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired session"
            )

        if actor.id == user_id:
            raise HTTPException(
                status_code=409,
                detail="Cannot modify your own permissions"
            )

        user = self.db.execute(
            select(User)
            .where(
                User.id == user_id
            )
            .with_for_update()
            .execution_options(
                populate_existing=True
            )
        ).scalar_one_or_none()

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        changed = False

        if role is not None:

            if role not in ("admin", "employee"):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid role"
                )

            if user.role != role:
                user.role = role
                changed = True

        if is_active is not None:

            if user.is_active != is_active:
                user.is_active = is_active
                changed = True

        if changed:
            revoke_user_sessions(
                self.db,
                user.id
            )

        self.db.commit()
        self.db.refresh(user)

        return user