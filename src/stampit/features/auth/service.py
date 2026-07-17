"""Google-login use case: verify token, upsert user, issue our JWT."""

from stampit.entities import User, UserRole, UserStatus
from stampit.services.config import Settings
from stampit.services.google_oauth import GoogleOAuthService
from stampit.services.repositories import UserRepository
from stampit.services.security import create_access_token


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        google: GoogleOAuthService,
        settings: Settings,
    ):
        self._users = users
        self._google = google
        self._settings = settings

    async def login_with_google(self, id_token: str) -> tuple[User, str]:
        claims = self._google.verify(id_token)
        is_admin = claims.email in self._settings.admin_email_set

        user = await self._users.get_by_google_sub(claims.sub)
        if user is None:
            user = await self._users.get_by_email(claims.email)

        if user is None:
            user = User(
                email=claims.email,
                google_sub=claims.sub,
                role=UserRole.admin if is_admin else UserRole.user,
                status=UserStatus.new,
                display_name=claims.name,
                avatar_url=claims.picture,
            )
            await self._users.add(user)
        else:
            # Keep the Google subject in sync and promote to admin if configured.
            user.google_sub = claims.sub
            if is_admin and user.role is not UserRole.admin:
                user.role = UserRole.admin

        token = create_access_token(self._settings, str(user.id))
        return user, token
