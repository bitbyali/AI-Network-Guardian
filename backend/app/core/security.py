import base64
import hashlib
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import Response

from app.core.config import get_settings

# OWASP 2024 Argon2id profile (19 MiB, t=2, p=1) — strong resistance with low VPS RAM overhead
_ph = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)


def hash_password(plain_password: str) -> str:
    return _ph.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return _ph.verify(password_hash, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def create_access_token(user_id: uuid.UUID, role: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "jti": secrets.token_hex(12),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.JWT_ACCESS_EXPIRE_MINUTES)).timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
        options={"require": ["sub", "role", "type", "exp", "iat"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Invalid token type")
    return payload


def generate_refresh_token() -> tuple[str, str, datetime]:
    """Return (raw_token, sha256_hex, expires_at)."""
    settings = get_settings()
    raw = secrets.token_urlsafe(48)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.JWT_REFRESH_EXPIRE_DAYS)
    return raw, digest, expires_at


def hash_refresh_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def set_auth_cookies(
    response: Response,
    access_token: str,
    refresh_token: str,
    csrf_token: str,
) -> None:
    settings = get_settings()
    access_max_age = settings.JWT_ACCESS_EXPIRE_MINUTES * 60
    refresh_max_age = settings.JWT_REFRESH_EXPIRE_DAYS * 86400

    response.set_cookie(
        key=settings.ACCESS_COOKIE_NAME,
        value=access_token,
        max_age=access_max_age,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=refresh_max_age,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="strict",
        path=f"{settings.API_V1_PREFIX}/auth",
    )
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=refresh_max_age,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite="strict",
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.ACCESS_COOKIE_NAME,
        path="/",
        secure=settings.COOKIE_SECURE,
        samesite="strict",
    )
    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        path=f"{settings.API_V1_PREFIX}/auth",
        secure=settings.COOKIE_SECURE,
        samesite="strict",
    )
    response.delete_cookie(
        key=settings.CSRF_COOKIE_NAME,
        path="/",
        secure=settings.COOKIE_SECURE,
        samesite="strict",
    )


def derive_agent_signing_key(raw_agent_token: str) -> bytes:
    """Derive 32-byte SHA-256 HMAC key from raw agent token (plaintext never stored)."""
    return hashlib.sha256(raw_agent_token.encode("utf-8")).digest()


def generate_agent_credentials() -> tuple[str, str]:
    """
    Generate one-time raw agent token and AES-256-GCM envelope-encrypted SHA-256 signing key.
    Plaintext token is returned ONCE to the administrator and never persisted.
    """
    settings = get_settings()
    raw_token = f"agk_{secrets.token_urlsafe(32)}"
    signing_key = derive_agent_signing_key(raw_token)
    aesgcm = AESGCM(bytes.fromhex(settings.AGENT_KEY_PEPPER))
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, signing_key, None)
    encoded = base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")
    return raw_token, encoded


def decrypt_agent_signing_key(secret_key_hash_enc: str) -> bytes:
    settings = get_settings()
    raw_blob = base64.urlsafe_b64decode(secret_key_hash_enc.encode("ascii"))
    nonce, ciphertext = raw_blob[:12], raw_blob[12:]
    aesgcm = AESGCM(bytes.fromhex(settings.AGENT_KEY_PEPPER))
    return aesgcm.decrypt(nonce, ciphertext, None)
