from __future__ import annotations

import inspect
from abc import ABC, abstractmethod

from userbot.core.dispatcher import registry


class BaseModule(ABC):
    name: str = "Base"
    version: str = "0.0"
    author: str = "Unknown"
    description: str = "Base module"
    enabled: bool = True

    def __init__(self) -> None:
        self.commands: list[str] = []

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

    def unregister_commands(self) -> None:
        for command_name in list(self.commands):
            registry.unregister(command_name)
            self.commands.remove(command_name)

    @abstractmethod
    def on_unload(self) -> None:
        raise NotImplementedError
