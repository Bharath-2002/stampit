"""Verify Google ID tokens sent by the frontend after Google Sign-In."""

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from pydantic import BaseModel

from stampit.services.config import Settings
from stampit.services.errors import UnauthorizedError


class GoogleClaims(BaseModel):
    sub: str
    email: str
    email_verified: bool = False
    name: str | None = None
    picture: str | None = None


class GoogleOAuthService:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._transport = google_requests.Request()

    def verify(self, token: str) -> GoogleClaims:
        if not self._settings.google_client_id:
            raise UnauthorizedError("Google login is not configured")
        try:
            info = id_token.verify_oauth2_token(
                token, self._transport, self._settings.google_client_id
            )
        except ValueError as exc:
            raise UnauthorizedError("Invalid Google token") from exc

        if not info.get("email"):
            raise UnauthorizedError("Google token has no email")
        return GoogleClaims(
            sub=info["sub"],
            email=info["email"].lower(),
            email_verified=bool(info.get("email_verified", False)),
            name=info.get("name"),
            picture=info.get("picture"),
        )
