"""Stamp endpoints: create (multipart), list own, and view one."""

import uuid
from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile
from pydantic import ValidationError as PydanticValidationError

from stampit.api.deps import ActiveUser, StampsServiceDep
from stampit.entities import Stamp, User
from stampit.features.common.schemas import UserPublic
from stampit.features.stamps.schemas import CreateStampRequest, StampOut
from stampit.services.errors import ValidationError

router = APIRouter(prefix="/stamps", tags=["stamps"])


def _to_out(stamp: Stamp, owner: User) -> StampOut:
    return StampOut(
        id=stamp.id,
        owner=UserPublic.model_validate(owner),
        image_url=stamp.image_url,
        thumbnail_url=stamp.thumbnail_url,
        definition=stamp.definition,
        description=stamp.description,
        visibility=stamp.visibility,
        place=stamp.place,
        lat=stamp.lat,
        lng=stamp.lng,
        weather=stamp.weather,
        created_at=stamp.created_at,
    )


@router.post("", response_model=StampOut)
async def create_stamp(
    user: ActiveUser,
    service: StampsServiceDep,
    image: Annotated[UploadFile, File()],
    data: Annotated[str, Form()] = "{}",
) -> StampOut:
    try:
        payload = CreateStampRequest.model_validate_json(data)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid stamp data: {exc.errors()}") from exc
    raw = await image.read()
    stamp = await service.create(
        user, raw, image.content_type or "application/octet-stream", payload
    )
    return _to_out(stamp, user)


@router.get("/me", response_model=list[StampOut])
async def my_stamps(user: ActiveUser, service: StampsServiceDep) -> list[StampOut]:
    stamps = await service.list_mine(user)
    return [_to_out(s, user) for s in stamps]


@router.get("/{stamp_id}", response_model=StampOut)
async def get_stamp(
    stamp_id: uuid.UUID, user: ActiveUser, service: StampsServiceDep
) -> StampOut:
    stamp, owner = await service.get_for_viewer(user, stamp_id)
    return _to_out(stamp, owner)
