from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.src.database.models.models import User, AuthSession, RefreshToken

from backend.src.auth.security import (
    hash_password,
    verify_password,
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
    get_access_expiry,
    get_refresh_expiry,
    DUMMY_PASSWORD_HASH
)


class DuplicateUserError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class AuthService:

    def __init__(self, db: Session):
        self.db = db

    def register(
        self,
        name: str,
        email: str,
        password: str
    ) -> User:
        email = email.strip().lower()

        user = User(
            name=name.strip(),
            email=email,
            password_hash=hash_password(password)
        )

        self.db.add(user)

        try:
            self.db.commit()
            self.db.refresh(user)

        except IntegrityError:
            self.db.rollback()
            raise DuplicateUserError(
                "Email already registered"
            )

        return user

    def _issue_tokens(
        self,
        user: User,
        auth_session: AuthSession
    ) -> dict:
        raw_refresh_token = generate_refresh_token()

        refresh_token = RefreshToken(
            token_hash=hash_refresh_token(raw_refresh_token),
            auth_session_id=auth_session.id
        )

        self.db.add(refresh_token)

        access_expiry = get_access_expiry(
            auth_session.expires_at
        )

        access_token = create_access_token(
            user_id=user.id,
            session_id=auth_session.id,
            expires_at=access_expiry
        )

        expires_in = max(
            0,
            int(
                (
                    access_expiry -
                    datetime.now(timezone.utc)
                ).total_seconds()
            )
        )

        return {
            "access_token": access_token,
            "refresh_token": raw_refresh_token,
            "token_type": "bearer",
            "expires_in": expires_in
        }

    def login(
        self,
        email: str,
        password: str
    ) -> dict:
        email = email.strip().lower()

        statement = (
            select(User)
            .where(User.email == email)
            .with_for_update()
        )

        user = self.db.execute(
            statement
        ).scalar_one_or_none()

        stored_hash = (
            user.password_hash
            if user is not None
            else DUMMY_PASSWORD_HASH
        )

        password_valid = verify_password(
            password,
            stored_hash
        )

        if (
            user is None
            or not password_valid
            or not user.is_active
        ):
            self.db.rollback()
            raise InvalidCredentialsError(
                "Invalid email or password"
            )

        auth_session = AuthSession(
            user_id=user.id,
            expires_at=get_refresh_expiry()
        )

        self.db.add(auth_session)
        self.db.flush()

        tokens = self._issue_tokens(
            user,
            auth_session
        )

        self.db.commit()

        return tokens

    def refresh(self, raw_token: str) -> dict:
        token_hash = hash_refresh_token(raw_token)

        statement = (
            select(
                RefreshToken.auth_session_id,
                AuthSession.user_id
            )
            .join(
                AuthSession,
                AuthSession.id == RefreshToken.auth_session_id
            )
            .where(
                RefreshToken.token_hash == token_hash
            )
        )

        token_info = self.db.execute(
            statement
        ).one_or_none()

        if token_info is None:
            self.db.rollback()
            raise InvalidCredentialsError(
                "Invalid refresh token"
            )

        session_id, user_id = token_info

        user = self.db.execute(
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()

        auth_session = self.db.execute(
            select(AuthSession)
            .where(
                AuthSession.id == session_id,
                AuthSession.user_id == user_id
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()

        now = datetime.now(timezone.utc)

        if (
            user is None
            or not user.is_active
            or auth_session is None
            or auth_session.revoked_at is not None
            or auth_session.expires_at <= now
        ):
            self.db.rollback()
            raise InvalidCredentialsError(
                "Invalid or expired session"
            )

        refresh_token = self.db.execute(
            select(RefreshToken)
            .where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.auth_session_id == session_id
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()

        if refresh_token is None:
            self.db.rollback()
            raise InvalidCredentialsError(
                "Invalid refresh token"
            )

        if refresh_token.used_at is not None:
            auth_session.revoked_at = now

            self.db.commit()

            raise InvalidCredentialsError(
                "Refresh token reuse detected. Login again."
            )

        refresh_token.used_at = now

        tokens = self._issue_tokens(
            user,
            auth_session
        )

        self.db.commit()

        return tokens

    def logout(
        self,
        user_id: str,
        session_id: str
    ) -> None:
        statement = (
            update(AuthSession)
            .where(
                AuthSession.id == session_id,
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None)
            )
            .values(
                revoked_at=datetime.now(timezone.utc)
            )
        )

        self.db.execute(statement)
        self.db.commit()

    def change_password(
        self,
        user_id: str,
        session_id: str,
        current_password: str,
        new_password: str
    ) -> None:
        user = self.db.execute(
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()

        if (
            user is None
            or not user.is_active
            or not verify_password(
                current_password,
                user.password_hash
            )
        ):
            self.db.rollback()
            raise InvalidCredentialsError(
                "Invalid current password"
            )

        now = datetime.now(timezone.utc)

        auth_session = self.db.execute(
            select(AuthSession)
            .where(
                AuthSession.id == session_id,
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at > now
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()

        if auth_session is None:
            self.db.rollback()
            raise InvalidCredentialsError(
                "Invalid or expired session"
            )

        user.password_hash = hash_password(
            new_password
        )

        statement = (
            update(AuthSession)
            .where(
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None)
            )
            .values(revoked_at=now)
        )

        self.db.execute(statement)
        self.db.commit()