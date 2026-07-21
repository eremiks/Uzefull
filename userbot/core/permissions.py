from __future__ import annotations

from typing import Optional

from userbot.core.config import settings


def is_owner(user_id: int) -> bool:
    return settings.bot_owner_id is not None and settings.bot_owner_id == user_id


def is_sudo(user_id: int) -> bool:
    if is_owner(user_id):
        return True
    return user_id in (settings.sudo_user_ids or [])


def is_whitelisted(user_id: int) -> bool:
    if settings.whitelist_user_ids is None:
        return True
    return user_id in settings.whitelist_user_ids


def is_blacklisted(user_id: int) -> bool:
    return user_id in (settings.blacklist_user_ids or [])


def has_permission(user_id: int, level: str) -> bool:
    if is_blacklisted(user_id):
        return False
    if level == "owner":
        return is_owner(user_id)
    if level == "sudo":
        return is_sudo(user_id)
    if level == "member":
        return is_whitelisted(user_id)
    return True
