# Uzefull Userbot - Architecture Overview

Uzefull is built on an asynchronous, modular architecture powered by Python 3.10+, Telethon, SQLAlchemy, and SQLite.

```
┌────────────────────────────────────────────────────────┐
│                   Telegram API Server                   │
└───────────────────────────┬────────────────────────────┘
                            │ (MTProto via Telethon)
                            ▼
┌────────────────────────────────────────────────────────┐
│                    UserbotClient                       │
└───────────────────────────┬────────────────────────────┘
                            │ (Incoming Event)
                            ▼
┌────────────────────────────────────────────────────────┐
│                   MiddlewareRegistry                   │
│   (security_middleware: Blacklists & Permissions)     │
└───────────────────────────┬────────────────────────────┘
                            │ (Allowed)
                            ▼
┌────────────────────────────────────────────────────────┐
│                  EventListenerRegistry                 │
│         (Priority-Sorted Event Listeners)              │
└───────────────────────────┬────────────────────────────┘
                            │ (Command Prefix Check)
                            ▼
┌────────────────────────────────────────────────────────┐
│                   CommandRegistry                      │
│        (Permission Check, Rate Limit, Handler)         │
└───────────────────────────┬────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────┐
│                     BaseModule                         │
│   (Ping, Eval, Help, Downloader, Stickers, PM Security)│
└────────────────────────────────────────────────────────┘
```

---

## 🏛️ Core Architecture Components

1. **Dispatcher (`userbot/core/dispatcher.py`)**:
   - `MiddlewareRegistry`: Pre-execution event processing (e.g. security middleware).
   - `EventListenerRegistry`: Priority-sorted event handlers (`priority=100` executes before `priority=50`).
   - `CommandRegistry`: Metadata indexing, permissions verification (`PermissionLevel`), and cooldown throttling.

2. **Database Engine (`userbot/core/database.py`)**:
   - Asynchronous SQLite session factory via `aiosqlite` and `SQLAlchemy`.
   - `SettingsService`: Thread-safe, cached key-value configuration layer supporting global, chat-scoped, and user-scoped settings.

3. **Module Loader & Plugins (`userbot/core/loader.py`, `userbot/core/plugins.py`)**:
   - Dynamic module discovery, loading, unloading, persistent enable/disable, and hot reloading.
   - External plugin isolation in `./plugins/` directory.

4. **Background Task Manager (`userbot/core/tasks.py`)**:
   - Managed background asyncio task execution with error callbacks and graceful cancellation.
