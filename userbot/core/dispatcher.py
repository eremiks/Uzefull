from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine

from telethon import events

from userbot.core.config import settings
from userbot.core.logger import logger
from userbot.core.permissions import has_permission, is_sudo
from userbot.core.security import PermissionLevel

_rate_limit_records: dict[tuple[int, str], float] = {}


def reset_rate_limit_records() -> None:
    _rate_limit_records.clear()



@dataclass
class CommandMetadata:
    name: str
    aliases: list[str] = field(default_factory=list)
    description: str = ""
    category: str = "General"
    usage: str = ""
    permission: PermissionLevel = PermissionLevel.MEMBER
    owner_only: bool = False
    sudo_allowed: bool = False
    admin_required: bool = False
    bot_required: bool = False
    private_only: bool = False
    group_only: bool = False
    rate_limit: int | None = None
    cooldown: int | None = None


class CommandRegistry:
    def __init__(self) -> None:
        self.commands: dict[str, Callable[..., Coroutine[Any, Any, Any]]] = {}
        self.metadata: dict[str, CommandMetadata] = {}

    def register(self, metadata: CommandMetadata, handler: Callable[..., Coroutine[Any, Any, Any]]) -> None:
        self.commands[metadata.name] = handler
        self.metadata[metadata.name] = metadata
        for alias in metadata.aliases:
            self.commands[alias] = handler
            self.metadata[alias] = metadata
        logger.debug("Registered command %s with aliases %s", metadata.name, metadata.aliases)

    def unregister(self, command_name: str) -> None:
        metadata = self.metadata.get(command_name)
        if not metadata:
            return
        names_to_remove = [name for name, md in self.metadata.items() if md is metadata]
        for name in names_to_remove:
            self.commands.pop(name, None)
            self.metadata.pop(name, None)
        logger.debug("Unregistered command %s", command_name)

    def get(self, name: str) -> Callable[..., Coroutine[Any, Any, Any]] | None:
        return self.commands.get(name)

    def get_metadata(self, name: str) -> CommandMetadata | None:
        return self.metadata.get(name)


registry = CommandRegistry()


MiddlewareFunc = Callable[[events.NewMessage.Event], Coroutine[Any, Any, bool]]


class MiddlewareRegistry:
    def __init__(self) -> None:
        self.middlewares: list[MiddlewareFunc] = []

    def register(self, func: MiddlewareFunc) -> None:
        if func not in self.middlewares:
            self.middlewares.append(func)
            logger.debug("Registered middleware %s", getattr(func, "__name__", str(func)))

    def unregister(self, func: MiddlewareFunc) -> None:
        self.middlewares = [m for m in self.middlewares if m != func]
        logger.debug("Unregistered middleware %s", getattr(func, "__name__", str(func)))

    async def process(self, event: events.NewMessage.Event) -> bool:
        for middleware in list(self.middlewares):
            try:
                allowed = await middleware(event)
                if not allowed:
                    return False
            except Exception as exc:
                logger.exception("Error in middleware %s: %s", getattr(middleware, "__name__", str(middleware)), exc)
                return False
        return True


middleware_registry = MiddlewareRegistry()


class EventListenerRegistry:
    def __init__(self) -> None:
        self.listeners: list[tuple[int, Any, Callable[..., Coroutine[Any, Any, Any]]]] = []

    def register(self, event_type: Any, handler: Callable[..., Coroutine[Any, Any, Any]], priority: int = 50) -> None:
        self.listeners.append((priority, event_type, handler))
        self.listeners.sort(key=lambda x: x[0], reverse=True)
        logger.debug("Registered listener %s for %s (priority %d)", getattr(handler, "__name__", str(handler)), event_type, priority)

    def unregister(self, handler: Callable[..., Coroutine[Any, Any, Any]]) -> None:
        self.listeners = [item for item in self.listeners if item[2] != handler]

    async def dispatch(self, event: events.NewMessage.Event) -> None:
        for priority, event_type, handler in list(self.listeners):
            try:
                if event_type is None or isinstance(event, event_type):
                    await handler(event)
            except Exception as exc:
                logger.exception("Error in event listener %s: %s", getattr(handler, "__name__", str(handler)), exc)


listener_registry = EventListenerRegistry()


def listener(event_type: Any = events.NewMessage, priority: int = 50) -> Callable[[Callable[..., Coroutine[Any, Any, Any]]], Callable[..., Coroutine[Any, Any, Any]]]:
    def decorator(func: Callable[..., Coroutine[Any, Any, Any]]) -> Callable[..., Coroutine[Any, Any, Any]]:
        setattr(func, "__event_listener__", (event_type, priority))
        if _should_register_function(func):
            listener_registry.register(event_type, func, priority=priority)
        return func

    return decorator



def _should_register_function(func: Callable[..., Coroutine[Any, Any, Any]]) -> bool:
    qualname = func.__qualname__
    if "<locals>" in qualname:
        return True
    return "." not in qualname



def command(name: str, aliases: list[str] | None = None, description: str = "", permission: PermissionLevel = PermissionLevel.MEMBER, **kwargs: Any) -> Callable[[Callable[..., Coroutine[Any, Any, Any]]], Callable[..., Coroutine[Any, Any, Any]]]:
    aliases = aliases or []

    def decorator(func: Callable[..., Coroutine[Any, Any, Any]]) -> Callable[..., Coroutine[Any, Any, Any]]:
        metadata = CommandMetadata(name=name, aliases=aliases, description=description, permission=permission, **kwargs)
        setattr(func, "__command_metadata__", metadata)
        if _should_register_function(func):
            registry.register(metadata, func)
        return func

    return decorator


def owner(func: Callable[..., Coroutine[Any, Any]]) -> Callable[..., Coroutine[Any, Any, Any]]:
    metadata = CommandMetadata(name=func.__name__, aliases=[], description=func.__doc__ or "", permission=PermissionLevel.OWNER)
    setattr(func, "__command_metadata__", metadata)
    if _should_register_function(func):
        registry.register(metadata, func)
    return func


def sudo(func: Callable[..., Coroutine[Any, Any]]) -> Callable[..., Coroutine[Any, Any, Any]]:
    metadata = CommandMetadata(name=func.__name__, aliases=[], description=func.__doc__ or "", permission=PermissionLevel.SUDO)
    setattr(func, "__command_metadata__", metadata)
    if _should_register_function(func):
        registry.register(metadata, func)
    return func


def private(func: Callable[..., Coroutine[Any, Any]]) -> Callable[..., Coroutine[Any, Any, Any]]:
    metadata = CommandMetadata(name=func.__name__, aliases=[], description=func.__doc__ or "", permission=PermissionLevel.MEMBER, private_only=True)
    setattr(func, "__command_metadata__", metadata)
    if _should_register_function(func):
        registry.register(metadata, func)
    return func


def group(func: Callable[..., Coroutine[Any, Any]]) -> Callable[..., Coroutine[Any, Any, Any]]:
    metadata = CommandMetadata(name=func.__name__, aliases=[], description=func.__doc__ or "", permission=PermissionLevel.MEMBER, group_only=True)
    setattr(func, "__command_metadata__", metadata)
    if _should_register_function(func):
        registry.register(metadata, func)
    return func


def rate_limit(seconds: int) -> Callable[[Callable[..., Coroutine[Any, Any, Any]]], Callable[..., Coroutine[Any, Any, Any]]]:
    def decorator(func: Callable[..., Coroutine[Any, Any, Any]]) -> Callable[..., Coroutine[Any, Any, Any]]:
        metadata = getattr(func, "__command_metadata__", None)
        if metadata is None:
            metadata = CommandMetadata(name=func.__name__)
        metadata.rate_limit = seconds
        metadata.cooldown = seconds
        setattr(func, "__command_metadata__", metadata)
        return func

    return decorator



def cooldown(seconds: int) -> Callable[[Callable[..., Coroutine[Any, Any, Any]]], Callable[..., Coroutine[Any, Any, Any]]]:
    return rate_limit(seconds)


def admin_required(func: Callable[..., Coroutine[Any, Any]]) -> Callable[..., Coroutine[Any, Any, Any]]:
    metadata = getattr(func, "__command_metadata__", None)
    if metadata is None:
        metadata = CommandMetadata(name=func.__name__)
    metadata.admin_required = True
    setattr(func, "__command_metadata__", metadata)
    return func


def bot_required(func: Callable[..., Coroutine[Any, Any]]) -> Callable[..., Coroutine[Any, Any, Any]]:
    metadata = getattr(func, "__command_metadata__", None)
    if metadata is None:
        metadata = CommandMetadata(name=func.__name__)
    metadata.bot_required = True
    setattr(func, "__command_metadata__", metadata)
    return func


def _check_context(event: events.NewMessage.Event, metadata: CommandMetadata) -> bool:
    if metadata.private_only and not event.is_private:
        return False
    if metadata.group_only and not event.is_group:
        return False
    if metadata.admin_required and not (event.is_channel or event.is_group):
        return False
    return True


def _check_rate_limit(user_id: int, metadata: CommandMetadata) -> bool:
    limit = metadata.rate_limit or metadata.cooldown
    if not limit:
        return True
    now = time.time()
    key = (user_id, metadata.name)
    last_called = _rate_limit_records.get(key, 0.0)
    if now - last_called < limit:
        return False
    _rate_limit_records[key] = now
    return True



async def respond(event: events.NewMessage.Event, text: str, **kwargs: Any) -> Any:
    if getattr(event, "out", False):
        try:
            return await event.edit(text, **kwargs)
        except Exception:
            return await event.reply(text, **kwargs)
    return await event.reply(text, **kwargs)


def check_permission(user_id: int, metadata: CommandMetadata, is_outgoing: bool = False) -> bool:
    return has_permission(user_id, metadata.permission.value, is_outgoing=is_outgoing)


async def handle_event(event: events.NewMessage.Event) -> None:
    sender_id = event.sender_id or 0
    is_outgoing = getattr(event, "out", False)

    if not await middleware_registry.process(event):
        return

    await listener_registry.dispatch(event)

    if not is_outgoing and not is_sudo(sender_id, is_outgoing=False):
        return

    text = getattr(event, "raw_text", None) or getattr(event, "text", "") or ""
    text = text.strip()

    from userbot.core.database import SettingsService
    from userbot.core.i18n import get_text
    prefix = await SettingsService.get_prefix()

    if not text.startswith(prefix):
        return

    parts = text[len(prefix) :].split()
    if not parts:
        return
    command_name, *args = parts

    alias_target = await SettingsService.get(f"alias_{command_name}")
    if alias_target:
        alias_parts = alias_target.split()
        command_name = alias_parts[0]
        args = alias_parts[1:] + args

    handler = registry.get(command_name)
    metadata = registry.get_metadata(command_name)

    if not handler or not metadata:
        return

    if not check_permission(sender_id, metadata, is_outgoing=is_outgoing):
        await respond(event, get_text("no_permission"))
        return

    if not _check_context(event, metadata):
        await respond(event, get_text("context_invalid"))
        return

    if not _check_rate_limit(sender_id, metadata):
        await respond(event, get_text("cooldown_wait", command=command_name))
        return

    logger.info("Executing command %s from %s", command_name, sender_id)
    try:
        await handler(event, *args)
    except Exception as exc:
        logger.exception("Error executing command %s: %s", command_name, exc)
        try:
            await respond(event, f"❌ **Error executing `{command_name}`:** `{exc}`")
        except Exception:
            pass


