from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock

from userbot.core.database import SettingsService, init_db
from userbot.core.dispatcher import handle_event, listener_registry, registry
from userbot.modules.afk import AFKModule
from userbot.modules.alias import AliasModule
from userbot.modules.filters import FiltersModule
from userbot.modules.ping import PingModule


@pytest.mark.asyncio
async def test_filters_module() -> None:
    await init_db()
    mod = FiltersModule()
    mod.setup()

    assert "filter" in registry.commands

    event = MagicMock()
    event.reply = AsyncMock()

    # Add filter
    await mod.add_filter_cmd(event, "hello", "Hello back!")
    event.reply.assert_called_with("✅ Filter added for trigger `hello`.")

    # Test listener matching
    in_event = MagicMock()
    in_event.out = False
    in_event.raw_text = "say hello to me"
    in_event.reply = AsyncMock()

    await mod.filter_listener(in_event)
    in_event.reply.assert_called_with("Hello back!")

    # Delete filter
    event.reply.reset_mock()
    await mod.del_filter_cmd(event, "hello")
    event.reply.assert_called_with("🗑️ Filter for `hello` removed.")

    mod.teardown()


@pytest.mark.asyncio
async def test_afk_module() -> None:
    await init_db()
    mod = AFKModule()
    mod.setup()

    assert "afk" in registry.commands

    event = MagicMock()
    event.reply = AsyncMock()

    # Enable AFK
    await mod.afk_cmd(event, "busy coding")
    assert AFKModule._afk_active is True
    event.reply.assert_called_once()
    assert "busy coding" in event.reply.call_args[0][0]

    # Test incoming message mention
    in_event = MagicMock()
    in_event.out = False
    in_event.is_private = True
    in_event.mentioned = False
    in_event.reply = AsyncMock()

    await mod.afk_listener(in_event)
    in_event.reply.assert_called_once()
    assert "busy coding" in in_event.reply.call_args[0][0]

    # Disable AFK via unafk
    event.reply.reset_mock()
    await mod.unafk_cmd(event)
    assert AFKModule._afk_active is False

    mod.teardown()


@pytest.mark.asyncio
async def test_alias_module() -> None:
    await init_db()
    alias_mod = AliasModule()
    ping_mod = PingModule()
    alias_mod.setup()
    ping_mod.setup()

    assert "alias" in registry.commands
    assert "ping" in registry.commands

    event = MagicMock()
    event.reply = AsyncMock()

    # Create alias: .p -> ping
    await alias_mod.add_alias_cmd(event, "p", "ping")
    event.reply.assert_called_with("✅ Alias `. p` mapped to `ping`.")

    # Call event via dispatcher using alias `.p`
    cmd_event = MagicMock()
    cmd_event.out = True
    cmd_event.sender_id = 100
    cmd_event.raw_text = ".p"
    cmd_event.is_private = True
    cmd_event.is_group = False
    cmd_event.reply = AsyncMock()

    await handle_event(cmd_event)
    # Ping handler should respond with "Pong"
    cmd_event.reply.assert_called_with("Pong")

    # Clean up alias
    await alias_mod.del_alias_cmd(event, "p")

    alias_mod.teardown()
    ping_mod.teardown()
