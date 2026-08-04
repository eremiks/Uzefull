from __future__ import annotations

import pytest
from pathlib import Path

from userbot.core.modules import install_module_with_report, uninstall_module, list_modules


@pytest.mark.asyncio
async def test_weather_module_native_architecture_loading() -> None:
    mod_path = Path("C:/Users/rmx/modullar/Weather.py").resolve()
    assert mod_path.exists()

    _, report = install_module_with_report(str(mod_path), module_name="Weather")
    assert report.name == "Weather"
    assert "havo" in report.commands
    assert "prognoz" in report.commands
    assert "harorat" in report.commands
    assert "shamol" in report.commands
    assert "namlik" in report.commands

    assert "weather" in [m.lower() for m in list_modules()]

    uninstall_module("Weather")


