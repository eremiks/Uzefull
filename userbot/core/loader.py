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


def read_file_safe(file_path: Path) -> tuple[str, str]:
    """Reads a file with automatic encoding detection and BOM stripping."""
    raw_bytes = file_path.read_bytes()
    notes = []

    # Strip UTF-8 BOM if present
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        raw_bytes = raw_bytes[3:]
        notes.append("UTF-8 BOM detected and automatically stripped")

    encodings = ["utf-8", "utf-16", "latin-1", "cp1252"]
    text = ""
    for enc in encodings:
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue

    if not text:
        text = raw_bytes.decode("utf-8", errors="replace")
        notes.append("Decoded using fallback replacement")

    return text, "; ".join(notes)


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
        module_path = f"userbot.modules.{module_name}"
        try:
            import sys
            if module_path in sys.modules:
                module = importlib.reload(sys.modules[module_path])
            else:
                module = importlib.import_module(module_path)

            module_class = self._find_module_class(module)
            if module_class is None:
                raise ImportError(f"No BaseModule subclass found in {module_name}")

            instance = module_class()
            instance.setup()
            self.loaded_modules[module_name] = instance
            logger.info("Loaded module %s (v%s)", module_name, instance.version)
            return instance
        except ModuleNotFoundError as err:
            logger.exception("Failed to load module %s due to missing dependency: %s", module_name, err)
            return None
        except Exception as exc:
            logger.exception("Failed to load module %s: %s", module_name, exc)
            return None

    def unload(self, module_name: str) -> bool:
        clean_target = Path(module_name).stem.lower().replace("ext_plugin_", "")

        matching_keys: list[str] = []
        for key, instance in list(self.loaded_modules.items()):
            key_clean = key.lower().replace("ext_plugin_", "")
            inst_name = getattr(instance, "name", "").lower()
            cls_name = instance.__class__.__name__.lower().replace("module", "")

            if clean_target in {key_clean, inst_name, cls_name, key.lower()}:
                matching_keys.append(key)

        if not matching_keys:
            return False

        for key in matching_keys:
            instance = self.loaded_modules.pop(key, None)
            if instance:
                try:
                    instance.teardown()
                except Exception as exc:
                    logger.exception("Error tearing down module %s: %s", key, exc)

        logger.info("Unloaded module %s (removed keys: %s)", module_name, matching_keys)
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
            code_str, enc_notes = read_file_safe(file_path)
            if enc_notes:
                logger.info("Module file %s encoding note: %s", file_path.name, enc_notes)

            spec = importlib.util.spec_from_file_location(f"ext_plugin_{module_name}", file_path)
            if not spec or not spec.loader:
                raise ImportError(f"Cannot create spec for {file_path}")

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            module_class = self._find_module_class(module, expected_name=module_name)
            if module_class is None:
                logger.error("✗ BaseModule not found in file %s", file_path.name)
                raise ImportError(f"Module class inheriting from BaseModule not found in {file_path}")

            logger.info("✓ Parsed AST for %s", file_path.name)
            logger.info("✓ Found BaseModule subclass: %s", module_class.__name__)

            instance = module_class()
            instance.setup()

            cmd_count = len(instance.commands)
            cmds_str = ", ".join(instance.commands) if instance.commands else "None"
            logger.info("✓ Registered commands: %s", cmds_str)

            if cmd_count == 0:
                logger.warning("⚠️ Module %s loaded with 0 registered commands", module_name)

            self.loaded_modules[module_name] = instance
            logger.info("✓ Module loaded successfully: %s (v%s) from %s", module_name, instance.version, file_path)
            return instance
        except ModuleNotFoundError as err:
            logger.exception("Missing dependency when loading %s: %s", file_path.name, err)
            return None
        except Exception as exc:
            logger.exception("Failed to load external module from %s: %s", file_path, exc)
            return None

    def _find_module_class(self, module: ModuleType, expected_name: str | None = None) -> type[BaseModule] | None:
        candidates: list[type[BaseModule]] = []
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if obj.__name__ != "BaseModule" and any(base.__name__ == "BaseModule" for base in obj.__mro__):
                if getattr(obj, "__module__", None) == module.__name__:
                    candidates.append(obj)

        if not candidates:
            return None

        if len(candidates) == 1:
            return candidates[0]

        if expected_name:
            for cand in candidates:
                if cand.__name__.lower().replace("module", "") == expected_name.lower():
                    return cand

        return candidates[0]



    def hot_reload(self, module_name: str, file_path: Path | None = None) -> BaseModule | None:
        self.unload(module_name)
        if file_path and file_path.exists():
            return self.load_plugin_from_file(file_path, name_override=module_name)
        return self.load(module_name)



module_loader = ModuleLoader(Path(__file__).resolve().parents[1] / "modules")



