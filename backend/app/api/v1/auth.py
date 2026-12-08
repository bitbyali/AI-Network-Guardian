import ctypes
import gc
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.core.rate_limit import enforce_login_rate_limit
from app.core.security import (
    clear_auth_cookies,
    create_access_token,
    generate_csrf_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    set_auth_cookies,
    verify_password,
)
from app.db.session import get_db, get_redis
from app.models.user import RefreshToken, User
from app.schemas.auth import AuthSessionResponse, LoginRequest, UserProfileResponse

router = APIRouter(prefix="/auth", tags=["auth"])

# Precomputed dummy Argon2id hash to equalize login timing when username does not exist
_DUMMY_ARGON2_HASH = hash_password("DummyTimingEqualizer#2026!")
gc.collect()
try:
    ctypes.CDLL("libc.so.6").malloc_trim(0)
except Exception:
    pass


@router.post("/login", response_model=AuthSessionResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> AuthSessionResponse:
    rl_key = await enforce_login_rate_limit(request, payload.username, redis)

    normalized_username = payload.username.strip()
    result = await db.execute(select(User).where(User.username == normalized_username))
    user = result.scalar_one_or_none()

    if user is None:
        verify_password(payload.password, _DUMMY_ARGON2_HASH)
        await record_audit_log(
            db,
            action="auth.login_failed",
            target_type="user",
            target_id=normalized_username,
            details={"reason": "invalid_credentials"},
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    if not user.is_active or not verify_password(payload.password, user.password_hash):
        await record_audit_log(
            db,
            actor_user_id=user.id,
            actor_role=user.role,
            action="auth.login_failed",
            target_type="user",
            target_id=str(user.id),
            details={"reason": "invalid_credentials_or_inactive"},
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    # Clear failed-login counter after valid authentication
    await redis.delete(rl_key)

    now = datetime.now(timezone.utc)
    user.last_login_at = now
    access_token = create_access_token(user.id, user.role)
    raw_refresh, refresh_sha256, refresh_exp = generate_refresh_token()
    csrf_token = generate_csrf_token()

    db.add(
        RefreshToken(
            user_id=user.id,
            token_sha256=refresh_sha256,
            expires_at=refresh_exp,
        )
    )
    await record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="auth.login_success",
        target_type="user",
        target_id=str(user.id),
    )
    await db.commit()
    await db.refresh(user)

    set_auth_cookies(response, access_token, raw_refresh, csrf_token)
    return AuthSessionResponse(
        user=UserProfileResponse.model_validate(user),
        csrf_token=csrf_token,
    )


@router.post("/refresh", response_model=AuthSessionResponse)
async def refresh_session(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthSessionResponse:
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if not raw_refresh:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing",
        )

    now = datetime.now(timezone.utc)
    digest = hash_refresh_token(raw_refresh)
    result = await db.execute(select(RefreshToken).where(RefreshToken.token_sha256 == digest))
    stored = result.scalar_one_or_none()

    if stored is None or stored.revoked_at is not None or stored.expires_at <= now:
        clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    user_res = await db.execute(select(User).where(User.id == stored.user_id))
    user = user_res.scalar_one_or_none()
    if user is None or not user.is_active:
        clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User inactive or not found",
        )

    # Rotate refresh token (single-use)
    stored.revoked_at = now
    new_access = create_access_token(user.id, user.role)
    new_raw_refresh, new_refresh_sha256, new_refresh_exp = generate_refresh_token()
    new_csrf = generate_csrf_token()

    db.add(
        RefreshToken(
            user_id=user.id,
            token_sha256=new_refresh_sha256,
            expires_at=new_refresh_exp,
        )
    )
    await record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="auth.token_refreshed",
        target_type="user",
        target_id=str(user.id),
    )
    await db.commit()

    set_auth_cookies(response, new_access, new_raw_refresh, new_csrf)
    return AuthSessionResponse(
        user=UserProfileResponse.model_validate(user),
        csrf_token=new_csrf,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if raw_refresh:
        digest = hash_refresh_token(raw_refresh)
        res = await db.execute(select(RefreshToken).where(RefreshToken.token_sha256 == digest))
        token_row = res.scalar_one_or_none()
        if token_row and token_row.revoked_at is None:
            token_row.revoked_at = datetime.now(timezone.utc)

    await record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="auth.logout",
        target_type="user",
        target_id=str(current_user.id),
    )
    await db.commit()

    clear_auth_cookies(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=UserProfileResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> UserProfileResponse:
    return UserProfileResponse.model_validate(current_user)
