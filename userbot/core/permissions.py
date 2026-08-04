from __future__ import annotations

from typing import Optional

from userbot.core.config import settings


def is_owner(user_id: int, is_outgoing: bool = False) -> bool:
    if is_outgoing:
        return True
    return settings.bot_owner_id is not None and settings.bot_owner_id == user_id


def is_sudo(user_id: int, is_outgoing: bool = False) -> bool:
    if is_outgoing or is_owner(user_id, is_outgoing):
        return True
    return user_id in (settings.sudo_user_ids or [])


def is_whitelisted(user_id: int) -> bool:
    if settings.whitelist_user_ids is None:
        return True
    return user_id in settings.whitelist_user_ids


def is_blacklisted(user_id: int) -> bool:
    return user_id in (settings.blacklist_user_ids or [])


async def async_is_blacklisted(user_id: int, chat_id: int | None = None) -> bool:
    if is_blacklisted(user_id):
        return True
    from userbot.core.database import SettingsService
    if await SettingsService.get_user(user_id, "blacklisted") == "1":
        return True
    if chat_id and await SettingsService.get_chat(chat_id, "blacklisted") == "1":
        return True
    return False


async def async_is_whitelisted(user_id: int, is_outgoing: bool = False) -> bool:
    if is_outgoing or is_owner(user_id, is_outgoing) or is_sudo(user_id, is_outgoing):
        return True
    if is_whitelisted(user_id):
        return True
    from userbot.core.database import SettingsService
    return await SettingsService.get_user(user_id, "whitelisted") == "1"


def has_permission(user_id: int, level: str, is_outgoing: bool = False) -> bool:
    if is_outgoing:
        return True
    if is_blacklisted(user_id):
        return False
    if level == "owner":
        return is_owner(user_id, is_outgoing)
    if level == "sudo":
        return is_sudo(user_id, is_outgoing)
    if level == "member":
        return is_whitelisted(user_id)
    return True



async def security_middleware(event: any) -> bool:
    sender_id = getattr(event, "sender_id", 0) or 0
    chat_id = getattr(event, "chat_id", None)
    if sender_id and not event.out:
        if await async_is_blacklisted(sender_id, chat_id):
            return False
    return True

