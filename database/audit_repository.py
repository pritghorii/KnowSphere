from database.connection import SessionLocal
from database.audit_models import AuditLog


class AuditRepository:

    @staticmethod
    def create(
        log_id: str,
        user_id: str | None,
        target_user_id: str | None,
        method: str,
        endpoint: str,
        status_code: int | None,
        duration_ms: int,
        response_completed: bool
    ):

        with SessionLocal() as db:

            audit_log = AuditLog(
                id=log_id,
                user_id=user_id,
                target_user_id=target_user_id,
                method=method,
                endpoint=endpoint,
                status_code=status_code,
                duration_ms=duration_ms,
                response_completed=response_completed
            )

            db.add(audit_log)
            db.commit()