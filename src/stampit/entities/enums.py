"""Domain enumerations shared across the app."""

import enum


class UserRole(str, enum.Enum):
    admin = "admin"
    user = "user"


class UserStatus(str, enum.Enum):
    """Account lifecycle. Gates what a user is allowed to do."""

    new = "new"                # logged in via Google, nothing else yet
    waitlisted = "waitlisted"  # asked to join the waitlist
    approved = "approved"      # admin approved; may complete profile
    active = "active"          # profile complete; full app access


class FriendshipStatus(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    declined = "declined"


class StampVisibility(str, enum.Enum):
    private = "private"
    friends = "friends"
    link = "link"


class ReactionType(str, enum.Enum):
    like = "like"
    love = "love"
    wow = "wow"
    laugh = "laugh"
    sad = "sad"
