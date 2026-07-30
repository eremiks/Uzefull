# Changelog

All notable changes to **Uzefull** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [0.1.0] - 2026-07-29

### Added
- **Core Framework**:
  - `CommandRegistry`, `@command`, `@owner`, `@sudo`, `@cooldown` decorators.
  - Priority-sorted `EventListenerRegistry` with `@listener(event_type, priority=int)` decorator.
  - `MiddlewareRegistry` for pre-execution event filtering and security checks.
  - Asynchronous SQLite storage layer backed by SQLAlchemy and `aiosqlite`.
  - `SettingsService` supporting global, chat-scoped, and user-scoped key-value caching.
  - `ModuleLoader` with plugin discovery, hot reloading, persistent enable/disable, and error recovery.
  - `TaskManager` for managed background asyncio task execution.
- **Built-in User Modules**:
  - `PingModule`: `.ping` response and latency calculation.
  - `EvalModule`: `.eval` async Python code execution.
  - `HelpModule`: `.help` interactive module & command auto-documentation.
  - `ShellModule`: `.sh` async process execution with output truncation file fallback.
  - `SettingsModule`: `.setprefix`, `.setval`, `.getval`.
  - `NotesModule`: `.save`, `.get`, `.notes`, `.clear`.
  - `FiltersModule`: `.filter`, `.stopfilter`, `.filters`.
  - `AFKModule`: `.afk`, `.unafk` with auto-replies and mention logging.
  - `AliasModule`: `.alias`, `.unalias`, `.aliases` with dynamic alias resolution.
  - `PMSecurityModule`: `.pmsecurity`, `.approve`, `.disapprove`, `.approved`, PM Gatekeeper & auto-block.
  - `SecurityManagerModule`: `.block`, `.unblock`, `.blacklists`, `.whitelist`, `.unwhitelist`, `.whitelists`.
  - `ModerationModule`: `.purge`, `.del`, `.ban`, `.unban`, `.mute`, `.unmute`.
  - `DownloaderModule`: `.download`, `.upload` with live `ProgressTracker` visual status updates.
  - `StickerToolsModule`: `.stkrinfo`, `.kang`.
  - `SystemToolsModule`: `.sysinfo`, `.stats`, `.qr`.
  - `AIModule`: `.ai`, `.ask`, `.summarize`.
  - `BackupModule`: `.backup`, `.restore`.
  - `FileManagerModule`: `.ls`, `.pwd`, `.mkdir`, `.rm`, `.cat`.
  - `PluginManagerModule`: `.install`, `.uninstall`, `.enable`, `.disable`, `.plugins`.
- **Packaging & Deployment**:
  - PyPI/Build packaging metadata in `pyproject.toml`.
  - Docker containerization (`Dockerfile`, `docker-compose.yml`) and `uzefull.service` systemd unit template.
  - GitHub Actions CI workflow (`ci.yml`) testing Python 3.10, 3.11, 3.12 across Linux and Windows.
  - GitHub Actions Release workflow (`release.yml`).
  - Comprehensive documentation (`docs/PLUGINS.md`, `docs/ARCHITECTURE.md`, `docs/CONTRIBUTING.md`).
