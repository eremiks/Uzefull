from __future__ import annotations

from telethon import TelegramClient
from telethon.sessions import StringSession

from userbot.core.config import settings
from userbot.core.logger import logger
from userbot.core.dispatcher import handle_event


class UserbotClient(TelegramClient):
    def __init__(self) -> None:
        session_name = settings.session_dir + "/main.session"
        super().__init__(session_name, settings.tg_api_id, settings.tg_api_hash)

    async def start_client(self) -> None:
        await self.start()
        self.add_event_handler(handle_event, event=__import__("telethon.events").events.NewMessage)
        logger.info("Telegram client started")
