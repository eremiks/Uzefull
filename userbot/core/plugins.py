from __future__ import annotations

import importlib
import shutil
from pathlib import Path
from typing import Optional

from userbot.core.logger import logger
from userbot.core.loader import module_loader
from userbot.core.config import settings


PLUGINS_PATH = Path(settings.plugins_dir)


def install_plugin(source_path: str, plugin_name: Optional[str] = None) -> Path:
    PLUGINS_PATH.mkdir(parents=True, exist_ok=True)
    target_name = plugin_name or Path(source_path).stem
    target_path = PLUGINS_PATH / f"{target_name}.py"
    shutil.copyfile(source_path, target_path)
    module_loader.hot_reload(target_name)
    logger.info("Installed plugin %s", target_name)
    return target_path


def uninstall_plugin(plugin_name: str) -> bool:
    target_path = PLUGINS_PATH / f"{plugin_name}.py"
    if not target_path.exists():
        return False
    target_path.unlink()
    module_loader.unload(plugin_name)
    logger.info("Uninstalled plugin %s", plugin_name)
    return True


def list_plugins() -> list[str]:
    if not PLUGINS_PATH.exists():
        return []
    return [p.stem for p in PLUGINS_PATH.glob("*.py")]


def plugin_path(plugin_name: str) -> Path:
    return PLUGINS_PATH / f"{plugin_name}.py"
