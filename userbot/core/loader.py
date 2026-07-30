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
        self.disabled_modules: set[str] = set()

    def discover(self) -> list[str]:
        return [module.name for module in pkgutil.iter_modules([str(self.modules_path)]) if not module.ispkg]

    async def is_disabled(self, module_name: str) -> bool:
        from userbot.core.database import SettingsService
        val = await SettingsService.get(f"module_disabled_{module_name}")
        return val == "1" or module_name in self.disabled_modules

    def load(self, module_name: str) -> BaseModule | None:
        module_path = f"{self.modules_path.name}.{module_name}"
        try:
            module = importlib.import_module(module_path)
            module = importlib.reload(module)

            module_class = self._find_module_class(module)
            if module_class is None:
                raise ImportError(f"No BaseModule subclass found in {module_name}")

            instance = module_class()
            instance.setup()
            self.loaded_modules[module_name] = instance
            logger.info("Loaded module %s (v%s)", module_name, instance.version)
            return instance
        except Exception as exc:
            logger.exception("Failed to load module %s: %s", module_name, exc)
            return None

    def unload(self, module_name: str) -> bool:
        if module_name not in self.loaded_modules:
            return False
        try:
            self.loaded_modules[module_name].teardown()
        except Exception as exc:
            logger.exception("Error tearing down module %s: %s", module_name, exc)
        del self.loaded_modules[module_name]
        logger.info("Unloaded module %s", module_name)
        return True

    async def disable_module(self, module_name: str) -> bool:
        from userbot.core.database import SettingsService
        self.disabled_modules.add(module_name)
        await SettingsService.set(f"module_disabled_{module_name}", "1")
        return self.unload(module_name)

    async def enable_module(self, module_name: str) -> bool:
        from userbot.core.database import SettingsService
        self.disabled_modules.discard(module_name)
        await SettingsService.delete(f"module_disabled_{module_name}")
        return self.load(module_name) is not None

    def load_plugin_from_file(self, file_path: Path, name_override: str | None = None) -> BaseModule | None:
        module_name = name_override or file_path.stem
        try:
            spec = importlib.util.spec_from_file_location(f"ext_plugin_{module_name}", file_path)
            if not spec or not spec.loader:
                raise ImportError(f"Cannot create spec for {file_path}")

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            module_class = self._find_module_class(module)
            if module_class is None:
                raise ImportError(f"No BaseModule subclass found in {file_path}")

            instance = module_class()
            instance.setup()
            self.loaded_modules[module_name] = instance
            logger.info("Loaded external plugin %s (v%s) from %s", module_name, instance.version, file_path)
            return instance
        except Exception as exc:
            logger.exception("Failed to load external plugin from %s: %s", file_path, exc)
            return None

    def _find_module_class(self, module: ModuleType) -> type[BaseModule] | None:
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if issubclass(obj, BaseModule) and obj is not BaseModule:
                return obj
        return None

    def hot_reload(self, module_name: str, file_path: Path | None = None) -> BaseModule | None:
        self.unload(module_name)
        if file_path and file_path.exists():
            return self.load_plugin_from_file(file_path, name_override=module_name)
        return self.load(module_name)



module_loader = ModuleLoader(Path(__file__).resolve().parents[1] / "modules")



