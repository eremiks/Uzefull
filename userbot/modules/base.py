from __future__ import annotations

import inspect
from abc import ABC, abstractmethod

from userbot.core.dispatcher import listener_registry, registry


class BaseModule(ABC):
    name: str = "Base"
    version: str = "0.0"
    author: str = "Unknown"
    description: str = "Base module"
    enabled: bool = True

    def __init__(self) -> None:
        self.commands: list[str] = []
        self._listeners: list[Any] = []

    def setup(self) -> None:
        self.on_load()
        self.register_commands()

    def teardown(self) -> None:
        self.on_unload()
        self.unregister_commands()

    @abstractmethod
    def on_load(self) -> None:
        raise NotImplementedError

    def register_commands(self) -> None:
        for _, method in inspect.getmembers(self, inspect.ismethod):
            metadata = getattr(method, "__command_metadata__", None)
            if metadata is not None:
                registry.register(metadata, method)
                self.commands.append(metadata.name)

            event_type = getattr(method, "__event_listener__", None)
            if event_type is not None:
                self._listeners.append(method)
                if isinstance(event_type, tuple):
                    ev_t, prio = event_type
                    listener_registry.register(ev_t, method, priority=prio)
                else:
                    listener_registry.register(event_type, method)

    def unregister_commands(self) -> None:
        for command_name in list(self.commands):
            registry.unregister(command_name)
        self.commands.clear()

        for handler in list(self._listeners):
            listener_registry.unregister(handler)
        self._listeners.clear()

    @abstractmethod
    def on_unload(self) -> None:
        raise NotImplementedError


