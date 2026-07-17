"""Admin endpoints: review the waitlist and approve members."""

import uuid

from fastapi import APIRouter

from stampit.api.deps import AdminServiceDep, AdminUser
from stampit.features.admin.schemas import ApproveResult, WaitlistEntry

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/waitlist", response_model=list[WaitlistEntry])
async def list_waitlist(admin: AdminUser, service: AdminServiceDep) -> list[WaitlistEntry]:
    users = await service.list_waitlist()
    return [WaitlistEntry.model_validate(u) for u in users]


@router.post("/waitlist/{user_id}/approve", response_model=ApproveResult)
async def approve_member(
    user_id: uuid.UUID, admin: AdminUser, service: AdminServiceDep
) -> ApproveResult:
    user, email_sent = await service.approve(admin, user_id)
    return ApproveResult(
        id=str(user.id), email=user.email, status=user.status, email_sent=email_sent
    )
