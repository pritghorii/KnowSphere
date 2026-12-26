import argparse

from sqlalchemy import select

from backend.database.connection import SessionLocal
from backend.src.database.models.models import User

from backend.src.auth.admin_service import (
    acquire_admin_lock,
    revoke_user_sessions
)


def create_first_admin(email: str):

    email = email.strip().lower()

    with SessionLocal() as db:

        acquire_admin_lock(db)

        existing_admin = db.execute(
            select(User.id)
            .where(
                User.role == "admin",
                User.is_active.is_(True)
            )
            .limit(1)
        ).scalar_one_or_none()

        if existing_admin is not None:
            raise SystemExit(
                "An active administrator already exists"
            )

        user = db.execute(
            select(User)
            .where(
                User.email == email
            )
            .with_for_update()
        ).scalar_one_or_none()

        if user is None:
            raise SystemExit("User not found")

        if not user.is_active:
            raise SystemExit("User account is inactive")

        user.role = "admin"

        revoke_user_sessions(
            db,
            user.id
        )

        db.commit()

        print("Administrator created successfully")
        print(f"Email: {email}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--email",
        required=True
    )

    args = parser.parse_args()

    create_first_admin(args.email)