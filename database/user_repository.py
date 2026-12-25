
from sqlalchemy import select

from database.connection import SessionLocal
from database.models import User


class UserRepository:

    def create(
        self,
        name: str,
        email: str,
        password_hash: str
    ) -> User:

        with SessionLocal.begin() as db:

            user = User(
                name=name,
                email=email,
                password_hash=password_hash
            )

            db.add(user)

            db.flush()

            db.refresh(user)

            return user

    def get_by_id(
        self,
        user_id: str
    ) -> User | None:

        with SessionLocal() as db:

            return db.get(
                User,
                user_id
            )

    def get_by_email(
        self,
        email: str
    ) -> User | None:

        with SessionLocal() as db:

            statement = select(User).where(
                User.email == email
            )

            return db.scalar(statement)
