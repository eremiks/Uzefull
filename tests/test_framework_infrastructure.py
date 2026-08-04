from __future__ import annotations

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock

from userbot.core.database import SettingsService, init_db
from userbot.core.dispatcher import handle_event, listener, listener_registry, middleware_registry
from userbot.core.loader import module_loader
from userbot.core.tasks import task_manager
from userbot.modules.help import HelpModule


@pytest.mark.asyncio
async def test_middleware_pipeline() -> None:
    blocked_calls = []

    async def blocking_middleware(event) -> bool:
        blocked_calls.append(event)
        return False  # Halt execution

    middleware_registry.register(blocking_middleware)

    event = MagicMock()
    event.sender_id = 123
    event.out = True

    await handle_event(event)

    assert len(blocked_calls) == 1
    middleware_registry.unregister(blocking_middleware)


@pytest.mark.asyncio
async def test_listener_priorities() -> None:
    execution_order = []

    async def low_priority_listener(event) -> None:
        execution_order.append("low")

    async def high_priority_listener(event) -> None:
        execution_order.append("high")

    listener_registry.register(None, low_priority_listener, priority=10)
    listener_registry.register(None, high_priority_listener, priority=100)

    event = MagicMock()
    await listener_registry.dispatch(event)

    assert execution_order == ["high", "low"]

    listener_registry.unregister(low_priority_listener)
    listener_registry.unregister(high_priority_listener)


@pytest.mark.asyncio
async def test_scoped_settings() -> None:
    await init_db()

    # Chat settings test
    await SettingsService.set_chat(1001, "welcome_msg", "Welcome to group!")
    val = await SettingsService.get_chat(1001, "welcome_msg")
    assert val == "Welcome to group!"

    await SettingsService.delete_chat(1001, "welcome_msg")
    assert await SettingsService.get_chat(1001, "welcome_msg") is None

    # User settings test
    await SettingsService.set_user(5005, "trust_level", "admin")
    val = await SettingsService.get_user(5005, "trust_level")
    assert val == "admin"

    await SettingsService.delete_user(5005, "trust_level")
    assert await SettingsService.get_user(5005, "trust_level") is None


@pytest.mark.asyncio
async def test_module_enable_disable() -> None:
    await init_db()

    # Test disabling and enabling a module
    await module_loader.disable_module("ping")
    assert await module_loader.is_disabled("ping") is True

    await module_loader.enable_module("ping")
    assert await module_loader.is_disabled("ping") is False


@pytest.mark.asyncio
async def test_task_manager() -> None:
    error_caught = []

    async def failing_background_task() -> None:
        await asyncio.sleep(0.01)
        raise ValueError("Task error")

    def error_cb(exc: Exception) -> None:
        error_caught.append(exc)

    task_id = task_manager.create_task(failing_background_task(), name="test_failing", on_error=error_cb)
    assert task_id is not None

    await asyncio.sleep(0.05)
    assert len(error_caught) == 1
    assert str(error_caught[0]) == "Task error"


@pytest.mark.asyncio
async def test_enhanced_help_module() -> None:
    mod = HelpModule()
    mod.setup()

    event = MagicMock()
    event.reply = AsyncMock()

    # Help all
    await mod.help_cmd(event)
    assert "Uzefull Modules" in (event.reply.call_args[0][0] if event.reply.call_args else event.edit.call_args[0][0])


    # Help command
    event.reply.reset_mock()
    await mod.help_cmd(event, "help")
    event.reply.assert_called_once()
    assert "Command:" in event.reply.call_args[0][0]

    mod.teardown()
