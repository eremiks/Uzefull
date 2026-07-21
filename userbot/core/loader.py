from __future__ import annotations

import importlib
import inspect
import pkgutil
from pathlib import Path
from types import ModuleType
from typing import Any

from userbot.core.logger import logger
from userbot.core.dispatcher import registry
from userbot.modules.base import BaseModule


class ModuleLoader:
    def __init__(self, modules_path: Path) -> None:
        self.modules_path = modules_path
        self.loaded_modules: dict[str, BaseModule] = {}

    def discover(self) -> list[str]:
        return [module.name for module in pkgutil.iter_modules([str(self.modules_path)]) if not module.ispkg]

    def load(self, module_name: str) -> BaseModule | None:
        module_path = f"{self.modules_path.name}.{module_name}"
        module = importlib.import_module(module_path)
        module = importlib.reload(module)

        module_class = self._find_module_class(module)
        if module_class is None:
            raise ImportError(f"No BaseModule subclass found in {module_name}")

        instance = module_class()
        instance.setup()
        self.loaded_modules[module_name] = instance
        self._register_module_commands(module)
        logger.info("Loaded module %s", module_name)
        return instance

    def unload(self, module_name: str) -> None:
        if module_name not in self.loaded_modules:
            raise KeyError(f"Module {module_name} is not loaded")
        self.loaded_modules[module_name].teardown()
        del self.loaded_modules[module_name]
        logger.info("Unloaded module %s", module_name)

    def _find_module_class(self, module: ModuleType) -> type[BaseModule] | None:
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if issubclass(obj, BaseModule) and obj is not BaseModule:
                return obj
        return None

    def _register_module_commands(self, module: ModuleType) -> None:
        module_class = self._find_module_class(module)
        if module_class is None:
            return

        instance = self.loaded_modules.get(module.__name__.split('.')[-1])
        if instance is None:
            return

        for _, method in inspect.getmembers(instance, inspect.ismethod):
            metadata = getattr(method, "__command_metadata__", None)
            if metadata is not None:
                from userbot.core.dispatcher import registry

                registry.register(metadata, method)

    def hot_reload(self, module_name: str) -> BaseModule | None:
        self.unload(module_name)
        return self.load(module_name)


module_loader = ModuleLoader(Path(__file__).resolve().parents[1] / "modules")
