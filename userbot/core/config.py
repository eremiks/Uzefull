from __future__ import annotations

import os
from typing import Optional

from pydantic_settings import BaseSettings


from pydantic import ConfigDict


class BotSettings(BaseSettings):
    model_config = ConfigDict(
        env_prefix="TG_",
        case_sensitive=False,
        env_file=".env",
    )

    tg_api_id: int | None = None
    tg_api_hash: str | None = None
    bot_owner_id: Optional[int] = None
    command_prefix: str = "."
    database_url: str = "sqlite+aiosqlite:///userbot.db"
    session_dir: str = "sessions"
    plugins_dir: str = "plugins"
    log_file: str = "userbot.log"
    locale: str = "en"
    sudo_user_ids: list[int] = []
    whitelist_user_ids: Optional[list[int]] = None
    blacklist_user_ids: list[int] = []


settings = BotSettings()
