import pytest
from unittest.mock import AsyncMock, MagicMock
from userbot.modules.eval import EvalModule


@pytest.mark.asyncio
async def test_eval_module_success() -> None:
    mod = EvalModule()
    event = MagicMock()
    event.out = True
    event.edit = AsyncMock()
    event.reply = AsyncMock()

    await mod.eval(event, "2", "+", "2")
    event.edit.assert_called_once_with("Result: `4`")


@pytest.mark.asyncio
async def test_eval_module_exception() -> None:
    mod = EvalModule()
    event = MagicMock()
    event.out = True
    event.edit = AsyncMock()
    event.reply = AsyncMock()

    await mod.eval(event, "1 / 0")
    event.edit.assert_called_once()
    assert "division by zero" in event.edit.call_args[0][0]

