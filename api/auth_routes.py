import jwt

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response
)

from sqlalchemy.orm import Session

from database.models import User

from auth.dependencies import (
    get_db,
    get_current_user,
    get_auth_context,
    AuthContext
)

from auth.service import (
    AuthService,
    DuplicateUserError,
    InvalidCredentialsError
)

from auth.security import decode_access_token
from auth.rate_limit import rate_limiter

from api.auth_schemas import (
    RegisterRequest,
    LoginRequest,
    UserResponse,
    TokenResponse,
    RefreshRequest,
    ChangePasswordRequest
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)

auth_router = router


def get_client_ip(request: Request) -> str:

    return (
        request.client.host
        if request.client
        else "unknown"
    )


def prevent_cache(response: Response):

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


def record_authenticated_user(
    request: Request,
    tokens: dict
):

    try:

        payload = decode_access_token(
            tokens["access_token"]
        )

        request.state.audit_user_id = payload["sub"]

    except (jwt.InvalidTokenError, KeyError):
        pass


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201
)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db)
):

    rate_limiter.check(
        key=f"register:{get_client_ip(request)}",
        limit=10,
        window=300
    )

    service = AuthService(db)

    try:

        user = service.register(
            name=payload.name,
            email=str(payload.email),
            password=payload.password
        )

        request.state.audit_target_user_id = user.id

        return user

    except DuplicateUserError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


@router.post(
    "/login",
    response_model=TokenResponse
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    email = str(payload.email).strip().lower()

    rate_limiter.check(
        key=f"login:ip:{get_client_ip(request)}",
        limit=30,
        window=300
    )

    rate_limiter.check(
        key=f"login:account:{email}",
        limit=5,
        window=300
    )

    service = AuthService(db)

    try:

        tokens = service.login(
            email=email,
            password=payload.password
        )

        record_authenticated_user(
            request,
            tokens
        )

        prevent_cache(response)

        return tokens

    except InvalidCredentialsError as error:

        raise HTTPException(
            status_code=401,
            detail=str(error),
            headers={"WWW-Authenticate": "Bearer"}
        )


@router.post(
    "/refresh",
    response_model=TokenResponse
)
def refresh(
    payload: RefreshRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    rate_limiter.check(
        key=f"refresh:{get_client_ip(request)}",
        limit=30,
        window=60
    )

    service = AuthService(db)

    try:

        tokens = service.refresh(
            payload.refresh_token
        )

        record_authenticated_user(
            request,
            tokens
        )

        prevent_cache(response)

        return tokens

    except InvalidCredentialsError as error:

        raise HTTPException(
            status_code=401,
            detail=str(error)
        )


@router.get(
    "/me",
    response_model=UserResponse
)
def get_me(
    response: Response,
    current_user: User = Depends(get_current_user)
):

    prevent_cache(response)

    return current_user


@router.post(
    "/logout",
    status_code=204,
    response_class=Response
)
def logout(
    context: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db)
):

    service = AuthService(db)

    service.logout(
        user_id=context.user.id,
        session_id=context.session_id
    )

    return Response(
        status_code=204,
        headers={"Cache-Control": "no-store"}
    )


@router.post(
    "/change-password",
    status_code=204,
    response_class=Response
)
def change_password(
    payload: ChangePasswordRequest,
    context: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db)
):

    rate_limiter.check(
        key=f"change-password:{context.user.id}",
        limit=5,
        window=300
    )

    service = AuthService(db)

    try:

        service.change_password(
            user_id=context.user.id,
            session_id=context.session_id,
            current_password=payload.current_password,
            new_password=payload.new_password
        )

        return Response(
            status_code=204,
            headers={"Cache-Control": "no-store"}
        )

    except InvalidCredentialsError as error:

        raise HTTPException(
            status_code=401,
            detail=str(error)
        )