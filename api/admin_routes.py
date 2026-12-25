from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Query,
    Request
)

from sqlalchemy.orm import Session

from database.models import User

from auth.dependencies import (
    get_db,
    AuthContext
)

from auth.permissions import (
    require_admin,
    require_admin_context
)

from auth.admin_service import AdminService

from api.auth_schemas import (
    UserResponse,
    UserUpdateRequest
)


router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"]
)


@router.get(
    "/users",
    response_model=list[UserResponse]
)
def get_users(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):

    service = AdminService(db)

    return service.get_users(
        offset=offset,
        limit=limit
    )


@router.get(
    "/users/{user_id}",
    response_model=UserResponse
)
def get_user(
    user_id: UUID,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):

    service = AdminService(db)

    user = service.get_user(
        user_id=str(user_id)
    )

    request.state.audit_target_user_id = user.id

    return user


@router.patch(
    "/users/{user_id}",
    response_model=UserResponse
)
def update_user(
    user_id: UUID,
    payload: UserUpdateRequest,
    request: Request,
    context: AuthContext = Depends(
        require_admin_context
    ),
    db: Session = Depends(get_db)
):

    service = AdminService(db)

    user = service.update_user(
        context=context,
        user_id=str(user_id),
        role=payload.role,
        is_active=payload.is_active
    )

    request.state.audit_target_user_id = user.id

    return user