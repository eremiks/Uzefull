from __future__ import annotations

import importlib
import shutil
from pathlib import Path
from typing import Optional

from userbot.core.logger import logger
from userbot.core.loader import module_loader
from userbot.core.config import settings


PLUGINS_PATH = Path(settings.plugins_dir)


def _check_safe_name(name: str) -> None:
    if "/" in name or "\\" in name or ".." in name:
        raise ValueError("Invalid plugin name: path traversal detected")


def install_plugin(source_path: str, plugin_name: Optional[str] = None) -> Path:
    PLUGINS_PATH.mkdir(parents=True, exist_ok=True)
    if plugin_name:
        _check_safe_name(plugin_name)
    target_name = plugin_name or Path(source_path).stem
    target_path = (PLUGINS_PATH / f"{target_name}.py").resolve()

    if not target_path.is_relative_to(PLUGINS_PATH.resolve()):
        raise ValueError("Invalid plugin name: path traversal detected")

    shutil.copyfile(source_path, target_path)
    module_loader.hot_reload(target_name, file_path=target_path)
    logger.info("Installed plugin %s", target_name)
    return target_path


def uninstall_plugin(plugin_name: str) -> bool:
    _check_safe_name(plugin_name)
    target_name = Path(plugin_name).stem
    target_path = (PLUGINS_PATH / f"{target_name}.py").resolve()

    if not target_path.is_relative_to(PLUGINS_PATH.resolve()):
        raise ValueError("Invalid plugin name: path traversal detected")

    if not target_path.exists():
        return False
    target_path.unlink()
    module_loader.unload(target_name)
    logger.info("Uninstalled plugin %s", target_name)
    return True


def list_plugins() -> list[str]:
    if not PLUGINS_PATH.exists():
        return []
    return [p.stem for p in PLUGINS_PATH.glob("*.py")]


def plugin_path(plugin_name: str) -> Path:
    _check_safe_name(plugin_name)
    target_name = Path(plugin_name).stem
    target_path = (PLUGINS_PATH / f"{target_name}.py").resolve()
    if not target_path.is_relative_to(PLUGINS_PATH.resolve()):
        raise ValueError("Invalid plugin name: path traversal detected")
    return target_path


def load_all_plugins() -> list[str]:
    PLUGINS_PATH.mkdir(parents=True, exist_ok=True)
    loaded: list[str] = []
    for path in PLUGINS_PATH.glob("*.py"):
        if path.name.startswith("__"):
            continue
        plugin_name = path.stem
        try:
            inst = module_loader.load_plugin_from_file(path, name_override=plugin_name)
            if inst:
                loaded.append(plugin_name)
        except Exception as exc:
            logger.error("Failed to load plugin %s: %s", plugin_name, exc)
    return loaded


