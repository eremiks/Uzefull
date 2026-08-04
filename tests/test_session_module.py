import pytest
from unittest.mock import AsyncMock, MagicMock
from userbot.modules.session import SessionModule


@pytest.mark.asyncio
async def test_session_module_list_empty(tmp_path, monkeypatch) -> None:
    empty_dir = tmp_path / "empty_sessions"
    empty_dir.mkdir(parents=True, exist_ok=True)
    mod = SessionModule()
    mod.manager.sessions_dir = empty_dir
    event = MagicMock()
    event.reply = AsyncMock()

    await mod.sessions(event)
    event.reply.assert_called_once_with("No sessions available")



@pytest.mark.asyncio
async def test_session_module_add_and_remove(tmp_path, monkeypatch) -> None:
    mod = SessionModule()
    mod.manager.sessions_dir = tmp_path
    event = MagicMock()
    event.reply = AsyncMock()

    # Add without args
    await mod.add_session(event)
    event.reply.assert_called_with("Usage: .addsession <name>")

    # Add session
    event.reply.reset_mock()
    await mod.add_session(event, "test_session")
    event.reply.assert_called_with("Session test_session created")

    # List sessions
    event.reply.reset_mock()
    await mod.sessions(event)
    assert "test_session" in event.reply.call_args[0][0]

    # Remove without args
    event.reply.reset_mock()
    await mod.remove_session(event)
    event.reply.assert_called_with("Usage: .removesession <name>")

    # Remove session
    event.reply.reset_mock()
    await mod.remove_session(event, "test_session")
    event.reply.assert_called_with("Removed session test_session")

    # Remove non-existent session
    event.reply.reset_mock()
    await mod.remove_session(event, "non_existent")
    event.reply.assert_called_with("Session not found")
