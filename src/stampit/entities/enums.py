"""Domain enumerations shared across the app."""

import enum


class UserRole(enum.StrEnum):
    admin = "admin"
    user = "user"


class UserStatus(enum.StrEnum):
    """Account lifecycle. Gates what a user is allowed to do."""

    new = "new"                # logged in via Google, nothing else yet
    waitlisted = "waitlisted"  # asked to join the waitlist
    approved = "approved"      # admin approved; may complete profile
    active = "active"          # profile complete; full app access


class FriendshipStatus(enum.StrEnum):
    pending = "pending"
    accepted = "accepted"
    declined = "declined"


class StampVisibility(enum.StrEnum):
    private = "private"
    friends = "friends"
    link = "link"


class ReactionType(enum.StrEnum):
    like = "like"
    love = "love"
    wow = "wow"
    laugh = "laugh"
    sad = "sad"
