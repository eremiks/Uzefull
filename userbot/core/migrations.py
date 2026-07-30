from __future__ import annotations

from userbot.core.database import SettingsService, async_session
from userbot.core.logger import logger

CURRENT_SCHEMA_VERSION: int = 1


async def check_and_run_migrations() -> None:
    version_str = await SettingsService.get("schema_version", default="0")
    current_version = int(version_str)

    if current_version < CURRENT_SCHEMA_VERSION:
        logger.info("Current schema version is %d. Upgrading to %d...", current_version, CURRENT_SCHEMA_VERSION)

        if current_version < 1:
            await _migrate_to_v1()

        await SettingsService.set("schema_version", str(CURRENT_SCHEMA_VERSION))
        logger.info("Schema migration complete. Database is at version %d.", CURRENT_SCHEMA_VERSION)


async def _migrate_to_v1() -> None:
    # Initial schema version baseline migration
    logger.info("Applying baseline schema migration (v1)...")
    await SettingsService.set("schema_baseline_applied", "1")
