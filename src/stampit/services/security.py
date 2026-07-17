"""JWT issuing and verification for our own session tokens."""

from datetime import UTC, datetime, timedelta

import jwt

from stampit.services.config import Settings
from stampit.services.errors import UnauthorizedError


def create_access_token(settings: Settings, subject: str) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expires_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(settings: Settings, token: str) -> str:
    """Return the subject (user id) or raise UnauthorizedError."""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Invalid or expired token") from exc
    subject = payload.get("sub")
    if not subject:
        raise UnauthorizedError("Malformed token")
    return subject
