from __future__ import annotations

import inspect
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine

from telethon import events

from userbot.core.config import settings
from userbot.core.logger import logger
from userbot.core.permissions import has_permission
from userbot.core.security import PermissionLevel


@dataclass
class CommandMetadata:
    name: str
    aliases: list[str] = field(default_factory=list)
    description: str = ""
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

    def get(self, name: str) -> Callable[..., Coroutine[Any, Any, Any]] | None:
        return self.commands.get(name)

    def get_metadata(self, name: str) -> CommandMetadata | None:
        return self.metadata.get(name)


registry = CommandRegistry()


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
    return True


def _check_rate_limit(_: int, __: CommandMetadata) -> bool:
    return True


def check_permission(user_id: int, metadata: CommandMetadata) -> bool:
    return has_permission(user_id, metadata.permission.value)


async def handle_event(event: events.NewMessage.Event) -> None:
    if not event.out:
        return

    text = event.raw_text.strip()
    if not text.startswith(settings.command_prefix):
        return

    command_name, *args = text[len(settings.command_prefix) :].split()
    handler = registry.get(command_name)
    metadata = registry.get_metadata(command_name)
    if not handler or not metadata:
        return

    if not check_permission(event.sender_id or 0, metadata):
        await event.reply("You do not have permission to run this command.")
        return

    if not _check_context(event, metadata):
        await event.reply("This command cannot be used in this context.")
        return

    logger.info("Executing command %s from %s", command_name, event.sender_id)
    await handler(event, *args)
