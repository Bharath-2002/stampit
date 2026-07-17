"""Join-the-waitlist use case."""

from datetime import UTC, datetime

from stampit.entities import User, UserStatus
from stampit.services.errors import ConflictError


class WaitlistService:
    async def join(self, user: User) -> User:
        """Idempotent for someone already waitlisted; rejects if past that stage."""
        if user.status is UserStatus.new:
            user.status = UserStatus.waitlisted
            user.waitlisted_at = datetime.now(UTC)
        elif user.status is UserStatus.waitlisted:
            pass  # already on the list — no-op
        else:
            raise ConflictError("You have already been approved")
        return user
