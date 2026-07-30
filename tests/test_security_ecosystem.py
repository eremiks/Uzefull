from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock

from userbot.core.database import SettingsService, init_db
from userbot.core.dispatcher import registry
from userbot.core.permissions import async_is_blacklisted, async_is_whitelisted, security_middleware
from userbot.modules.moderation import ModerationModule
from userbot.modules.pm_security import PMSecurityModule
from userbot.modules.security_manager import SecurityManagerModule


@pytest.mark.asyncio
async def test_dynamic_permissions_and_middleware() -> None:
    await init_db()

    # Test dynamic blacklist
    await SettingsService.set_user(777, "blacklisted", "1")
    assert await async_is_blacklisted(777) is True

    event = MagicMock()
    event.sender_id = 777
    event.chat_id = 777
    event.out = False

    allowed = await security_middleware(event)
    assert allowed is False  # Blocked by security middleware

    # Clean up
    await SettingsService.delete_user(777, "blacklisted")
    assert await async_is_blacklisted(777) is False


@pytest.mark.asyncio
async def test_pm_security_module() -> None:
    await init_db()
    mod = PMSecurityModule()
    mod.setup()

    assert "approve" in registry.commands
    assert "disapprove" in registry.commands

    event = MagicMock()
    event.reply = AsyncMock()

    # Toggle off
    await mod.toggle_pmsec(event, "off")
    assert await SettingsService.get("pm_security_enabled") == "0"

    # Toggle on
    await mod.toggle_pmsec(event, "on")
    assert await SettingsService.get("pm_security_enabled") == "1"

    # Test approve command
    event.is_reply = False
    event.is_private = False
    await mod.approve_cmd(event, "8888")
    event.reply.assert_called_with("✅ User `8888` has been **approved** for PMs.")
    assert await SettingsService.get_user(8888, "pm_approved") == "1"

    # Test Gatekeeper Listener for unapproved PM
    await SettingsService.delete_user(9999, "pm_warn_count")
    in_event = MagicMock()
    in_event.is_private = True
    in_event.out = False
    in_event.sender_id = 9999  # Unapproved user
    in_event.reply = AsyncMock()

    await mod.pm_gatekeeper_listener(in_event)

    in_event.reply.assert_called_once()
    assert "PM Protection Enabled" in in_event.reply.call_args[0][0]

    mod.teardown()


@pytest.mark.asyncio
async def test_security_manager_module() -> None:
    await init_db()
    mod = SecurityManagerModule()
    mod.setup()

    assert "block" in registry.commands
    assert "whitelist" in registry.commands

    event = MagicMock()
    event.reply = AsyncMock()
    event.is_group = False
    event.is_reply = False
    event.is_private = False

    # Block user
    await mod.block_cmd(event, "5555")
    event.reply.assert_called_with("🚫 User `5555` has been **blacklisted**.")
    assert await SettingsService.get_user(5555, "blacklisted") == "1"

    # Whitelist user
    await mod.whitelist_cmd(event, "6666")
    event.reply.assert_called_with("⭐ User `6666` has been **whitelisted**.")
    assert await SettingsService.get_user(6666, "whitelisted") == "1"

    mod.teardown()


@pytest.mark.asyncio
async def test_moderation_module() -> None:
    mod = ModerationModule()
    mod.setup()

    assert "purge" in registry.commands
    assert "ban" in registry.commands

    event = MagicMock()
    event.reply = AsyncMock()
    event.is_reply = True

    reply_msg = MagicMock()
    reply_msg.delete = AsyncMock()
    event.get_reply_message = AsyncMock(return_value=reply_msg)
    event.delete = AsyncMock()

    # Delete single message
    await mod.delete_cmd(event)
    reply_msg.delete.assert_called_once()

    mod.teardown()
