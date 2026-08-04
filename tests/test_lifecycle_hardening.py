from __future__ import annotations

import pytest
from pathlib import Path

from userbot.core.dispatcher import registry, listener_registry
from userbot.core.loader import module_loader
from userbot.core.modules import install_module_with_report, uninstall_module, list_modules


@pytest.mark.asyncio
async def test_module_lifecycle_complete_unload() -> None:
    # 1. Load standalone module
    src_file = Path("DriverSearch.py").resolve()
    assert src_file.exists()

    instance, report = install_module_with_report(str(src_file), module_name="DriverSearch")
    assert "DriverSearch" in module_loader.loaded_modules

    # Verify commands registered in dispatcher
    assert registry.get("ds") is not None
    assert registry.get("unlock") is not None
    assert registry.get("lock") is not None

    # 2. Unload case-insensitively (.unload driversearch)
    unloaded = module_loader.unload("driversearch")
    assert unloaded is True

    # 3. Assert complete lifecycle cleanup
    assert "DriverSearch" not in module_loader.loaded_modules
    assert "driversearch" not in module_loader.loaded_modules

    # Commands must be purged from registry
    assert registry.get("ds") is None
    assert registry.get("unlock") is None
    assert registry.get("lock") is None

    # Re-unload returns False (since now truly unloaded)
    assert module_loader.unload("driversearch") is False


@pytest.mark.asyncio
async def test_uninstall_module_unloads_external_memory_module() -> None:
    mod_path = Path("C:/Users/rmx/modullar/Weather.py").resolve()
    assert mod_path.exists()

    install_module_with_report(str(mod_path), module_name="Weather")
    assert "Weather" in module_loader.loaded_modules
    assert registry.get("havo") is not None

    # Uninstall unloads from memory even if not in plugins dir
    unloaded = uninstall_module("Weather")
    assert unloaded is True
    assert "Weather" not in module_loader.loaded_modules
    assert registry.get("havo") is None
