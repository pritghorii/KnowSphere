from fastapi import Depends, HTTPException

from backend.src.database.models.models import User

from backend.src.auth.dependencies import (
    AuthContext,
    get_auth_context
)


def require_admin_context(
    context: AuthContext = Depends(get_auth_context)
) -> AuthContext:

    if context.user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator permission required"
        )

    return context


def require_admin(
    context: AuthContext = Depends(require_admin_context)
) -> User:

    return context.user