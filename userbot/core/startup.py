from __future__ import annotations

import asyncio
from pathlib import Path

from userbot.core.client import UserbotClient
from userbot.core.config import settings
from userbot.core.loader import module_loader
from userbot.core.logger import logger


async def run() -> None:
    session_dir = Path(settings.session_dir)
    session_dir.mkdir(parents=True, exist_ok=True)

    client = UserbotClient()

    for module_name in module_loader.discover():
        try:
            module_loader.load(module_name)
        except Exception as exc:
            logger.error("Failed to load module %s: %s", module_name, exc)

    await client.start_client()
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(run())
