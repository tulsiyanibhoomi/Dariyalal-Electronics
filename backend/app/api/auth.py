from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.dependencies import get_current_active_user, verify_csrf_origin
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LogoutResponse,
    RefreshResponse,
    RegisterRequest,
    TokenResponse,
    UserPublicResponse,
)
from app.services.auth_service import (
    AuthServiceError,
    authenticate_user,
    register_customer,
    revoke_refresh_token,
    rotate_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_refresh_cookie(
    response: Response, raw_refresh_token: str, settings: Settings
) -> None:
    """Attach the refresh token as an HttpOnly cookie."""
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=raw_refresh_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite=settings.refresh_cookie_samesite,
        path=settings.refresh_cookie_path,
        domain=settings.refresh_cookie_domain,
    )


def _clear_refresh_cookie(response: Response, settings: Settings) -> None:
    """Delete the refresh token cookie from the client."""
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path=settings.refresh_cookie_path,
        domain=settings.refresh_cookie_domain,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite=settings.refresh_cookie_samesite,
    )


@router.post(
    "/register",
    response_model=UserPublicResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new customer account",
)
async def register(
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> UserPublicResponse:
    """Public customer registration endpoint (always assigns CUSTOMER role)."""
    try:
        user = await register_customer(db, payload)
    except AuthServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.detail,
        ) from exc
    return UserPublicResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate user and issue access & refresh tokens",
)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate with email/password, return JWT access token and set refresh cookie."""
    user_agent = request.headers.get("user-agent")
    ip_address = request.client.host if request.client else None

    try:
        user, access_token, expires_in, raw_refresh = await authenticate_user(
            db,
            payload,
            user_agent=user_agent,
            ip_address=ip_address,
        )
    except AuthServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.detail,
        ) from exc

    settings = get_settings()
    _set_refresh_cookie(response, raw_refresh, settings)
    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=UserPublicResponse.model_validate(user),
    )


@router.get(
    "/me",
    response_model=UserPublicResponse,
    status_code=status.HTTP_200_OK,
    summary="Get the currently authenticated user's profile",
)
async def get_me(
    current_user: User = Depends(get_current_active_user),
) -> UserPublicResponse:
    """Return safe profile details for the authenticated active user."""
    return UserPublicResponse.model_validate(current_user)


@router.post(
    "/refresh",
    response_model=RefreshResponse,
    status_code=status.HTTP_200_OK,
    summary="Rotate refresh token and issue a new JWT access token",
    dependencies=[Depends(verify_csrf_origin)],
)
async def refresh_token(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> RefreshResponse:
    """Read HttpOnly refresh cookie, rotate token safely, and return new access token."""
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    if not raw_refresh:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token cookie is missing.",
        )

    user_agent = request.headers.get("user-agent")
    ip_address = request.client.host if request.client else None

    try:
        access_token, expires_in, new_raw_refresh = await rotate_refresh_token(
            db,
            raw_refresh,
            user_agent=user_agent,
            ip_address=ip_address,
        )
    except AuthServiceError as exc:
        _clear_refresh_cookie(response, settings)
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.detail,
        ) from exc

    _set_refresh_cookie(response, new_raw_refresh, settings)
    return RefreshResponse(
        access_token=access_token,
        expires_in=expires_in,
    )


@router.post(
    "/logout",
    response_model=LogoutResponse,
    status_code=status.HTTP_200_OK,
    summary="Revoke current refresh token and clear cookie",
    dependencies=[Depends(verify_csrf_origin)],
)
async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> LogoutResponse:
    """Revoke the active refresh token record and clear the HttpOnly cookie."""
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    await revoke_refresh_token(db, raw_refresh)
    _clear_refresh_cookie(response, settings)
    return LogoutResponse(message="Logged out successfully.")
