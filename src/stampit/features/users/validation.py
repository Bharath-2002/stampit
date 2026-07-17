"""Username normalization and format rules."""

import re

from stampit.services.errors import ValidationError

# 3-20 chars, starts with a letter, then letters / digits / underscores.
_USERNAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,19}$")

_RESERVED = {
    "admin", "api", "root", "stampit", "me", "support", "help",
    "about", "settings", "stamp", "stamps", "user", "users", "null",
}


def normalize_username(raw: str) -> str:
    """Lowercase + validate a username, or raise ValidationError."""
    name = raw.strip().lower()
    if not _USERNAME_RE.match(name):
        raise ValidationError(
            "Username must be 3-20 characters, start with a letter, and use "
            "only letters, numbers, or underscores"
        )
    if name in _RESERVED:
        raise ValidationError("That username is reserved")
    return name
