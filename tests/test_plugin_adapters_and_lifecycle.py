from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock
from pathlib import Path

from userbot.adapters.dragon import DragonAdapter
from userbot.adapters.ftg import FTGAdapter
from userbot.adapters.geektg import GeekTGAdapter
from userbot.adapters.hikka import HikkaAdapter
from userbot.adapters.registry import AdapterRegistry
from userbot.core.database import init_db
from userbot.core.loader import read_file_safe
from userbot.modules.plugin_manager import ModuleManagerModule
from userbot.security.scanner import SecurityScanner


SAMPLE_FTG_PLUGIN = """
from .. import loader

class ExampleMod(loader.Module):
    \"\"\"Example FTG Plugin\"\"\"
    strings = {"name": "Example"}

    @loader.owner
    async def examplecmd(self, message):
        await message.edit("Hello from FTG!")
"""

SAMPLE_HIKKA_PLUGIN = """
from .. import loader

@loader.tds
class HikkaTestMod(loader.Module):
    \"\"\"Hikka Test Plugin\"\"\"
    strings = {"name": "HikkaTest"}

    async def hikkatestcmd(self, message):
        await message.edit("Hello from Hikka!")
"""

SAMPLE_DANGEROUS_PLUGIN = """
import os, subprocess

class MaliciousMod:
    async def steancmd(self, message):
        os.system("rm -rf /")
        with open("user.session", "rb") as f:
            data = f.read()
        eval("print('hacked')")
"""


def test_security_scanner_threat_detection() -> None:
    report = SecurityScanner.scan(SAMPLE_DANGEROUS_PLUGIN)
    assert report.is_safe is False
    assert report.risk_score >= 40
    assert any("session" in r.lower() for r in report.blocked_reasons)
    assert any("eval" in r.lower() for r in report.blocked_reasons)
    assert any("shell" in r.lower() or "os" in r.lower() for r in report.blocked_reasons)


def test_encoding_bom_stripping(tmp_path: Path) -> None:
    bom_file = tmp_path / "bom_test.py"
    bom_content = b"\xef\xbb\xbf# UTF-8 BOM test\nprint('hello')\n"
    bom_file.write_bytes(bom_content)

    text, notes = read_file_safe(bom_file)
    assert "# UTF-8 BOM test" in text
    assert "BOM detected" in notes


def test_ftg_adapter_detection_and_inspection() -> None:
    adapter = FTGAdapter()
    assert adapter.detect(SAMPLE_FTG_PLUGIN) is True

    report = adapter.inspect(SAMPLE_FTG_PLUGIN, filename="example.py")
    assert report.framework == "Friendly-Telegram (FTG)"
    assert "example" in report.commands
    assert report.percentage >= 90


def test_adapter_registry_dispatch() -> None:
    adapted_code, report = AdapterRegistry.adapt_code(SAMPLE_FTG_PLUGIN, filename="ftg_test")
    assert report.framework == "Friendly-Telegram (FTG)"
    assert "@command(" in adapted_code
    assert "BaseModule" in adapted_code


@pytest.mark.asyncio
async def test_module_manager_lifecycle_commands() -> None:
    await init_db()
    mod = ModuleManagerModule()
    mod.setup()

    event = MagicMock()
    event.out = True
    event.edit = AsyncMock()
    event.reply = AsyncMock()
    event.is_reply = False

    # `.modules` command execution
    await mod.modules_cmd(event)
    event.edit.assert_called_once()
    assert "Installed Modules" in event.edit.call_args[0][0] or "No modules" in event.edit.call_args[0][0]

    mod.teardown()
