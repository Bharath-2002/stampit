"""Collection endpoints: CRUD, membership, cover, and profile highlights."""

import uuid

from fastapi import APIRouter, Response, status

from stampit.api.deps import ActiveUser, CollectionsServiceDep
from stampit.entities import Collection, Stamp
from stampit.features.collections.schemas import (
    AddStampRequest,
    CollectionDetail,
    CollectionSummary,
    CreateCollectionRequest,
    UpdateCollectionRequest,
)
from stampit.features.common.schemas import UserPublic
from stampit.features.stamps.schemas import StampOut

router = APIRouter(prefix="/collections", tags=["collections"])


def _summary(collection: Collection, cover: Stamp | None, count: int) -> CollectionSummary:
    return CollectionSummary(
        id=collection.id,
        title=collection.title,
        cover_image_url=cover.image_url if cover else None,
        stamp_count=count,
        created_at=collection.created_at,
    )


@router.post("", response_model=CollectionSummary)
async def create_collection(
    body: CreateCollectionRequest, user: ActiveUser, service: CollectionsServiceDep
) -> CollectionSummary:
    collection = await service.create(user, body.title)
    return _summary(collection, None, 0)


@router.get("/me", response_model=list[CollectionSummary])
async def my_collections(
    user: ActiveUser, service: CollectionsServiceDep
) -> list[CollectionSummary]:
    cards = await service.list_for_owner(user)
    return [_summary(c, cover, count) for c, cover, count in cards]


@router.get("/user/{username}", response_model=list[CollectionSummary])
async def user_collections(
    username: str, user: ActiveUser, service: CollectionsServiceDep
) -> list[CollectionSummary]:
    _owner, cards = await service.list_for_user(user, username)
    return [_summary(c, cover, count) for c, cover, count in cards]


@router.get("/{collection_id}", response_model=CollectionDetail)
async def get_collection(
    collection_id: uuid.UUID, user: ActiveUser, service: CollectionsServiceDep
) -> CollectionDetail:
    collection, owner, stamps = await service.get_detail(user, collection_id)
    return CollectionDetail(
        id=collection.id,
        title=collection.title,
        owner=UserPublic.model_validate(owner),
        cover_stamp_id=collection.cover_stamp_id,
        stamp_count=len(stamps),
        created_at=collection.created_at,
        stamps=[StampOut.from_entity(s, owner) for s in stamps],
    )


async def _summary_after(
    service: CollectionsServiceDep, user: ActiveUser, collection: Collection
) -> CollectionSummary:
    """Return the up-to-date summary (cover + count) for one collection."""
    for c, cover, count in await service.list_for_owner(user):
        if c.id == collection.id:
            return _summary(c, cover, count)
    return _summary(collection, None, 0)


@router.patch("/{collection_id}", response_model=CollectionSummary)
async def update_collection(
    collection_id: uuid.UUID,
    body: UpdateCollectionRequest,
    user: ActiveUser,
    service: CollectionsServiceDep,
) -> CollectionSummary:
    collection = await service.update(
        user, collection_id, title=body.title, cover_stamp_id=body.cover_stamp_id
    )
    return await _summary_after(service, user, collection)


@router.delete("/{collection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_collection(
    collection_id: uuid.UUID, user: ActiveUser, service: CollectionsServiceDep
) -> Response:
    await service.delete(user, collection_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{collection_id}/stamps", response_model=CollectionSummary)
async def add_stamp(
    collection_id: uuid.UUID,
    body: AddStampRequest,
    user: ActiveUser,
    service: CollectionsServiceDep,
) -> CollectionSummary:
    collection = await service.add_stamp(user, collection_id, body.stamp_id)
    return await _summary_after(service, user, collection)


@router.delete("/{collection_id}/stamps/{stamp_id}", response_model=CollectionSummary)
async def remove_stamp(
    collection_id: uuid.UUID,
    stamp_id: uuid.UUID,
    user: ActiveUser,
    service: CollectionsServiceDep,
) -> CollectionSummary:
    collection = await service.remove_stamp(user, collection_id, stamp_id)
    return await _summary_after(service, user, collection)
