from __future__ import annotations

import pytest

from userbot.core.database import SettingsService, init_db


@pytest.mark.asyncio
async def test_database_init_and_settings() -> None:
    await init_db()

    # Get non-existent key
    val = await SettingsService.get("test_key")
    assert val is None

    # Set key
    await SettingsService.set("test_key", "test_val")
    val = await SettingsService.get("test_key")
    assert val == "test_val"

    # Update key
    await SettingsService.set("test_key", "updated_val")
    val = await SettingsService.get("test_key")
    assert val == "updated_val"

    # Delete key
    deleted = await SettingsService.delete("test_key")
    assert deleted is True

    # Confirm deletion
    val = await SettingsService.get("test_key")
    assert val is None

    # Delete non-existent key
    deleted_again = await SettingsService.delete("test_key")
    assert deleted_again is False
