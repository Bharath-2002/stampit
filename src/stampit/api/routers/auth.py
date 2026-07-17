"""Auth endpoints: Google login and the self-view."""

from fastapi import APIRouter

from stampit.api.deps import AuthServiceDep, CurrentUser
from stampit.features.auth.schemas import GoogleLoginRequest, TokenResponse
from stampit.features.common.schemas import UserPrivate

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/google", response_model=TokenResponse)
async def google_login(body: GoogleLoginRequest, auth: AuthServiceDep) -> TokenResponse:
    user, token = await auth.login_with_google(body.id_token)
    return TokenResponse(access_token=token, user=UserPrivate.model_validate(user))


@router.get("/me", response_model=UserPrivate)
async def me(user: CurrentUser) -> UserPrivate:
    return UserPrivate.model_validate(user)
