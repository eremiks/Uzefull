import sys
from pathlib import Path
from typing import Optional

from pydantic import AliasChoices, ConfigDict, Field
from pydantic_settings import BaseSettings


class BotSettings(BaseSettings):
    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    tg_api_id: int | None = Field(default=None, validation_alias=AliasChoices("api_id", "tg_api_id"))
    tg_api_hash: str | None = Field(default=None, validation_alias=AliasChoices("api_hash", "tg_api_hash"))
    bot_owner_id: Optional[int] = Field(default=None, validation_alias=AliasChoices("owner_id", "bot_owner_id"))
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


def reload_settings() -> BotSettings:
    global settings
    env_file = Path(".env").resolve()
    new_settings = BotSettings(_env_file=env_file if env_file.exists() else None)
    for field in BotSettings.model_fields:
        setattr(settings, field, getattr(new_settings, field))
    return settings



def ensure_configuration(interactive: bool | None = None) -> BotSettings:
    global settings
    reload_settings()

    if settings.tg_api_id and settings.tg_api_hash:
        return settings

    # Determine if stdin is an interactive TTY
    if interactive is None:
        interactive = sys.stdin.isatty() if hasattr(sys.stdin, "isatty") else False

    if not interactive:
        sys.stderr.write(
            "\n❌ ERROR: Missing Telegram API credentials (API_ID and API_HASH).\n\n"
            "Please create a '.env' file in the project root or set environment variables:\n\n"
            "  API_ID=123456\n"
            "  API_HASH=your_telegram_api_hash\n\n"
            "Obtain your credentials from https://my.telegram.org\n\n"
        )
        sys.exit(1)

    print("\n✨ Welcome to Uzefull Userbot First-Run Setup Wizard! ✨\n")
    print("No Telegram API credentials were found in .env or environment variables.")
    print("You can obtain your API_ID and API_HASH for free at: https://my.telegram.org\n")

    # Prompt API_ID
    api_id: int | None = None
    while api_id is None:
        try:
            val = input("👉 Enter your Telegram API_ID (e.g. 123456): ").strip()
            if not val.isdigit():
                print("❌ API_ID must be a numeric integer. Please try again.")
                continue
            api_id = int(val)
        except (KeyboardInterrupt, EOFError):
            print("\nSetup cancelled.")
            sys.exit(1)

    # Prompt API_HASH
    api_hash: str = ""
    while not api_hash:
        try:
            val = input("👉 Enter your Telegram API_HASH: ").strip()
            if len(val) < 8:
                print("❌ API_HASH appears too short. Please try again.")
                continue
            api_hash = val
        except (KeyboardInterrupt, EOFError):
            print("\nSetup cancelled.")
            sys.exit(1)

    # Write .env file
    env_path = Path(".env").resolve()
    env_content = (
        f"# Uzefull Userbot Configuration\n"
        f"API_ID={api_id}\n"
        f"API_HASH={api_hash}\n"
        f"COMMAND_PREFIX=.\n"
        f"DATABASE_URL=sqlite+aiosqlite:///userbot.db\n"
        f"SESSION_DIR=sessions\n"
        f"PLUGINS_DIR=plugins\n"
        f"LOG_LEVEL=INFO\n"
    )
    env_path.write_text(env_content, encoding="utf-8")

    import os
    os.environ["API_ID"] = str(api_id)
    os.environ["API_HASH"] = api_hash
    os.environ["TG_API_ID"] = str(api_id)
    os.environ["TG_API_HASH"] = api_hash

    reload_settings()

    if not settings.tg_api_id or not settings.tg_api_hash:
        sys.stderr.write("❌ ERROR: Failed to load credentials from .env after writing.\n")
        sys.exit(1)

    print("\n✅ Configuration successfully loaded into memory!\n")
    return settings


