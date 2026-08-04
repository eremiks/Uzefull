import pytest
from unittest.mock import AsyncMock, MagicMock
from userbot.core import dispatcher
from userbot.core.security import PermissionLevel


@pytest.mark.asyncio
async def test_handle_event_ignored_cases() -> None:
    event = MagicMock()
    event.out = False
    # Not outgoing message
    await dispatcher.handle_event(event)

    event.out = True
    event.raw_text = "hello"  # No prefix
    await dispatcher.handle_event(event)


@pytest.mark.asyncio
async def test_handle_event_execution() -> None:
    mock_handler = AsyncMock()

    @dispatcher.command("disptest", description="Disp test")
    async def disptest_cmd(evt, *args):
        await mock_handler(evt, *args)

    event = MagicMock()
    event.out = True
    event.raw_text = ".disptest arg1 arg2"
    event.sender_id = 12345
    event.is_private = True
    event.is_group = False
    event.reply = AsyncMock()

    # Mock permission to pass
    dispatcher.registry.get_metadata("disptest").permission = PermissionLevel.MEMBER

    await dispatcher.handle_event(event)
    mock_handler.assert_called_once_with(event, "arg1", "arg2")


@pytest.mark.asyncio
async def test_handle_event_no_permission(monkeypatch) -> None:
    @dispatcher.command("owneronlycmd", permission=PermissionLevel.OWNER)
    async def owner_cmd(evt, *args):
        pass

    event = MagicMock()
    event.out = False
    event.raw_text = ".owneronlycmd"
    event.sender_id = 99999  # Sudo user, not owner
    event.reply = AsyncMock()

    monkeypatch.setattr(dispatcher.settings, "bot_owner_id", 11111)
    monkeypatch.setattr(dispatcher.settings, "sudo_user_ids", [99999])

    await dispatcher.handle_event(event)
    event.reply.assert_called_once()




@pytest.mark.asyncio
async def test_handle_event_context_mismatch() -> None:
    @dispatcher.command("groupcmd", group_only=True)
    async def group_cmd(evt, *args):
        pass

    event = MagicMock()
    event.out = True
    event.raw_text = ".groupcmd"
    event.sender_id = 12345
    event.is_private = True
    event.is_group = False
    event.reply = AsyncMock()

    await dispatcher.handle_event(event)
    event.reply.assert_called_once_with("This command cannot be used in this context.")


def test_decorators() -> None:
    @dispatcher.owner
    async def owner_func(evt):
        pass

    @dispatcher.sudo
    async def sudo_func(evt):
        pass

    @dispatcher.private
    async def private_func(evt):
        pass

    @dispatcher.group
    async def group_func(evt):
        pass

    @dispatcher.rate_limit(5)
    async def rl_func(evt):
        pass

    @dispatcher.admin_required
    async def admin_func(evt):
        pass

    @dispatcher.bot_required
    async def bot_func(evt):
        pass

    assert dispatcher.registry.get_metadata("owner_func").permission == PermissionLevel.OWNER
    assert dispatcher.registry.get_metadata("sudo_func").permission == PermissionLevel.SUDO
    assert dispatcher.registry.get_metadata("private_func").private_only is True
    assert dispatcher.registry.get_metadata("group_func").group_only is True
    assert getattr(rl_func, "__command_metadata__").rate_limit == 5
    assert getattr(admin_func, "__command_metadata__").admin_required is True
    assert getattr(bot_func, "__command_metadata__").bot_required is True


@pytest.mark.asyncio
async def test_handle_event_sudo_execution(monkeypatch) -> None:
    mock_handler = AsyncMock()

    @dispatcher.command("sudocmd", permission=PermissionLevel.SUDO)
    async def sudocmd_func(evt, *args):
        await mock_handler(evt, *args)

    monkeypatch.setattr(dispatcher.settings, "bot_owner_id", 11111)
    monkeypatch.setattr(dispatcher.settings, "sudo_user_ids", [22222])

    event = MagicMock()
    event.out = False  # Message from sudo user, not owner
    event.sender_id = 22222
    event.raw_text = ".sudocmd test"
    event.is_private = True
    event.is_group = False
    event.reply = AsyncMock()

    await dispatcher.handle_event(event)
    mock_handler.assert_called_once_with(event, "test")


@pytest.mark.asyncio
async def test_handle_event_rate_limit() -> None:
    dispatcher.reset_rate_limit_records()

    @dispatcher.command("rltest", rate_limit=10)
    async def rl_command(evt, *args):
        pass

    event = MagicMock()
    event.out = True
    event.sender_id = 33333
    event.raw_text = ".rltest"
    event.is_private = True
    event.is_group = False
    event.reply = AsyncMock()

    # First call should succeed
    await dispatcher.handle_event(event)
    event.reply.assert_not_called()

    # Immediate second call should be rate-limited
    await dispatcher.handle_event(event)
    event.reply.assert_called_once_with("Please wait before using `rltest` again.")


@pytest.mark.asyncio
async def test_handle_event_exception_catching() -> None:
    @dispatcher.command("errcmd")
    async def err_command(evt, *args):
        raise ValueError("Something went wrong")

    event = MagicMock()
    event.out = True
    event.sender_id = 44444
    event.raw_text = ".errcmd"
    event.is_private = True
    event.is_group = False
    event.reply = AsyncMock()

    await dispatcher.handle_event(event)
    event.reply.assert_called_once_with("❌ **Error executing `errcmd`:** `Something went wrong`")

