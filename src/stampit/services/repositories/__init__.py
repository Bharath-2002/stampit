"""Repositories — pure data access over entities, one per aggregate."""

from stampit.services.repositories.collections import CollectionRepository
from stampit.services.repositories.feed import FeedRepository
from stampit.services.repositories.friendships import FriendshipRepository
from stampit.services.repositories.stamps import StampRepository
from stampit.services.repositories.users import UserRepository

__all__ = [
    "CollectionRepository",
    "FeedRepository",
    "FriendshipRepository",
    "StampRepository",
    "UserRepository",
]
