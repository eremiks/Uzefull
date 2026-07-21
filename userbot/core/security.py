from __future__ import annotations

from enum import Enum
from typing import Optional

from userbot.core.config import settings


class PermissionLevel(Enum):
    OWNER = "owner"
    SUDO = "sudo"
    MEMBER = "member"


def is_owner(user_id: int) -> bool:
    return settings.bot_owner_id == user_id


def has_sudo(user_id: int, sudo_ids: Optional[list[int]] = None) -> bool:
    if sudo_ids is None:
        sudo_ids = []
    return user_id in sudo_ids or is_owner(user_id)
