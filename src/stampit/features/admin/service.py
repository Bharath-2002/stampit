"""Admin use cases: list the waitlist and approve members (triggers email)."""

import logging
import uuid
from datetime import UTC, datetime

from stampit.entities import User, UserStatus
from stampit.features.admin.emails import welcome_email
from stampit.services.config import Settings
from stampit.services.email import EmailSender
from stampit.services.errors import ConflictError, NotFoundError
from stampit.services.repositories import UserRepository

logger = logging.getLogger("stampit.admin")


class AdminService:
    def __init__(
        self, users: UserRepository, email_sender: EmailSender, settings: Settings
    ):
        self._users = users
        self._email = email_sender
        self._settings = settings

    async def list_waitlist(self) -> list[User]:
        return await self._users.list_by_status(UserStatus.waitlisted)

    async def approve(self, admin: User, user_id: uuid.UUID) -> tuple[User, bool]:
        user = await self._users.get(user_id)
        if user is None:
            raise NotFoundError("User not found")
        if user.status in (UserStatus.approved, UserStatus.active):
            raise ConflictError("User is already approved")
        if user.status is not UserStatus.waitlisted:
            raise ConflictError("User has not joined the waitlist")

        user.status = UserStatus.approved
        user.approved_at = datetime.now(UTC)
        user.approved_by_id = admin.id

        email_sent = await self._send_welcome(user)
        return user, email_sent

    async def _send_welcome(self, user: User) -> bool:
        subject, html, text = welcome_email(user, self._settings.frontend_url)
        try:
            await self._email.send(
                to=user.email, subject=subject, html=html, text=text
            )
            return True
        except Exception:  # noqa: BLE001 - approval must not fail if email does
            logger.exception("Failed to send welcome email to %s", user.email)
            return False
