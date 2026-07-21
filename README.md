# UserBot Framework

A clean-architecture, modular Telegram userbot framework built with Python 3.12+, Telethon, SQLAlchemy, APScheduler, aiohttp, and Loguru.

## Phase 1: Core Architecture

This initial phase includes:

- Package structure and clean architecture layout
- Configuration via `pydantic-settings`
- Telethon client wrapper and command dispatcher
- Module discovery and dynamic loading
- SQLAlchemy async database support with model definitions
- APScheduler integration
- Loguru logging setup
- Built-in `PingModule`
- Root entrypoint at `main.py`

## Getting Started

1. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```

2. Set environment variables for the first run:
   - `TG_API_ID`
   - `TG_API_HASH`
   - `BOT_OWNER_ID` (optional)
   - `DATABASE_URL` (defaults to `sqlite+aiosqlite:///userbot.db`)

3. Run the bot:
   ```bash
   python main.py
   ```

## Architecture

- `userbot/core/` contains infrastructure services and startup orchestration.
- `userbot/modules/` contains self-contained capabilities that can be discovered and loaded at runtime.
- `userbot/database/` contains SQLAlchemy schema definitions and database helpers.
- `tests/` contains unit tests for the framework core.
