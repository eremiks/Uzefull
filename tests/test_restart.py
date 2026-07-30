import pytest
from unittest.mock import AsyncMock, MagicMock
from userbot.modules.restart import RestartModule


@pytest.mark.asyncio
async def test_restart_module() -> None:
    mod = RestartModule()
    event = MagicMock()
    event.reply = AsyncMock()

    with pytest.raises(SystemExit) as exc_info:
        await mod.restart(event)

    event.reply.assert_called_once_with("Restarting...")
    assert "Restart requested" in str(exc_info.value)
