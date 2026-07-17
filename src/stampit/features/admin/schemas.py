"""Admin-facing schemas."""

from datetime import datetime

from stampit.features.common.schemas import ApiModel, UserPublic


class WaitlistEntry(UserPublic):
    email: str
    waitlisted_at: datetime | None = None


class ApproveResult(ApiModel):
    id: str
    email: str
    status: str
    email_sent: bool
