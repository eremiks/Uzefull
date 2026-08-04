from __future__ import annotations

import asyncio
from pathlib import Path

from userbot.core.client import UserbotClient
from userbot.core.config import settings
from userbot.core.database import init_db
from userbot.core.loader import module_loader
from userbot.core.logger import logger
from userbot.core.plugins import load_all_plugins
from userbot.core.scheduler import start_scheduler


async def run() -> None:
    from userbot.core.config import ensure_configuration, settings
    ensure_configuration()

    session_dir = Path(settings.session_dir)
    session_dir.mkdir(parents=True, exist_ok=True)

    plugins_dir = Path(settings.plugins_dir)
    plugins_dir.mkdir(parents=True, exist_ok=True)


    logger.info("Initializing database...")
    await init_db()

    from userbot.core.migrations import check_and_run_migrations
    await check_and_run_migrations()


    from userbot.core.dispatcher import middleware_registry
    from userbot.core.permissions import security_middleware
    middleware_registry.register(security_middleware)

    logger.info("Starting scheduler...")
    start_scheduler()


    client = UserbotClient()

    logger.info("Loading built-in modules...")
    for module_name in module_loader.discover():
        try:
            if await module_loader.is_disabled(module_name):
                logger.info("Skipping disabled module %s", module_name)
                continue
            module_loader.load(module_name)
        except Exception as exc:
            logger.error("Failed to load module %s: %s", module_name, exc)


    logger.info("Loading external plugins...")
    try:
        load_all_plugins()
    except Exception as exc:
        logger.error("Failed to load external plugins: %s", exc)

    await client.start_client()
    await client.run_until_disconnected()


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()


