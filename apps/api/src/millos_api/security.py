from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from fastapi import HTTPException, status
from pwdlib import PasswordHash

from millos_api.config import get_settings

password_hash = PasswordHash.recommended()
_dummy_hash = password_hash.hash("not-a-real-user-password-constant")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str | None) -> bool:
    return password_hash.verify(password, hashed or _dummy_hash) and hashed is not None


def create_access_token(user_id: UUID) -> tuple[str, int]:
    settings = get_settings()
    if settings.jwt_secret is None:
        raise HTTPException(status_code=503, detail="Authentication is not configured")
    duration = max(5, settings.access_token_minutes) * 60
    if settings.app_env == "development":
        duration = max(1, min(settings.development_session_days, 30)) * 86400
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "iss": settings.jwt_issuer,
        "iat": now,
        "exp": now + timedelta(seconds=duration),
        "jti": __import__("uuid").uuid4().hex,
    }
    token = jwt.encode(payload, settings.jwt_secret.get_secret_value(), algorithm="HS256")
    return token, duration


def decode_access_token(token: str) -> UUID:
    settings = get_settings()
    if settings.jwt_secret is None:
        raise HTTPException(status_code=503, detail="Authentication is not configured")
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            issuer=settings.jwt_issuer,
            options={"require": ["sub", "exp", "iat", "iss"]},
        )
        return UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, KeyError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
