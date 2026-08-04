from __future__ import annotations

import importlib
import shutil
from pathlib import Path
from typing import Optional

import aiohttp
from userbot.adapters.registry import AdapterRegistry, CompatibilityReport
from userbot.core.config import settings
from userbot.core.loader import module_loader, read_file_safe
from userbot.core.logger import logger
from userbot.security.scanner import SecurityScanner

MODULES_PATH = Path(settings.plugins_dir)


def _check_safe_name(name: str) -> None:
    if "/" in name or "\\" in name or ".." in name:
        raise ValueError("Invalid module name: path traversal detected")


def get_modules_path() -> Path:
    try:
        import sys
        if "userbot.core.plugins" in sys.modules:
            return getattr(sys.modules["userbot.core.plugins"], "PLUGINS_PATH", MODULES_PATH)
    except Exception:
        pass
    return MODULES_PATH



def install_module_with_report(source_path: str, module_name: Optional[str] = None, plugin_name: Optional[str] = None) -> tuple[Path, CompatibilityReport]:
    target_dir = get_modules_path()
    target_dir.mkdir(parents=True, exist_ok=True)
    actual_name = module_name or plugin_name
    if actual_name:
        _check_safe_name(actual_name)

    src_p = Path(source_path)
    target_name = actual_name or src_p.stem
    target_path = (target_dir / f"{target_name}.py").resolve()

    if not target_path.is_relative_to(target_dir.resolve()):
        raise ValueError("Invalid module name: path traversal detected")

    raw_code, _ = read_file_safe(src_p)

    sec_report = SecurityScanner.scan(raw_code, filename=target_name)
    if not sec_report.is_safe:
        raise ValueError(sec_report.summary())

    adapted_code, report = AdapterRegistry.adapt_code(raw_code, filename=target_name)

    target_path.write_text(adapted_code, encoding="utf-8")
    module_loader.hot_reload(target_name, file_path=target_path)
    logger.info("Installed module %s (%s adapter)", target_name, report.framework)
    return target_path, report


def install_module(source_path: str, module_name: Optional[str] = None, plugin_name: Optional[str] = None) -> Path:
    target_path, _ = install_module_with_report(source_path, module_name=module_name, plugin_name=plugin_name)
    return target_path


async def download_module_from_url(url: str, module_name: Optional[str] = None, plugin_name: Optional[str] = None) -> tuple[Path, CompatibilityReport]:
    if not url.startswith("http://") and not url.startswith("https://"):
        url = "https://" + url

    async with aiohttp.ClientSession() as session:
        async with session.get(url, timeout=15) as resp:
            if resp.status != 200:
                raise ValueError(f"HTTP Error {resp.status} downloading module from URL")
            code = await resp.text()

    target_dir = get_modules_path()
    target_dir.mkdir(parents=True, exist_ok=True)
    actual_name = module_name or plugin_name
    target_name = actual_name or url.split("/")[-1].replace(".py", "").split("?")[0] or "downloaded_module"
    target_path = (target_dir / f"{target_name}.py").resolve()

    if not target_path.is_relative_to(target_dir.resolve()):
        raise ValueError("Invalid module name: path traversal detected")

    sec_report = SecurityScanner.scan(code, filename=target_name)
    if not sec_report.is_safe:
        raise ValueError(sec_report.summary())

    adapted_code, report = AdapterRegistry.adapt_code(code, filename=target_name)
    target_path.write_text(adapted_code, encoding="utf-8")
    module_loader.hot_reload(target_name, file_path=target_path)
    logger.info("Downloaded and installed module %s from %s", target_name, url)
    return target_path, report


def uninstall_module(module_name: str) -> bool:
    _check_safe_name(module_name)
    target_dir = get_modules_path()
    target_name = Path(module_name).stem
    target_path = (target_dir / f"{target_name}.py").resolve()

    if not target_path.is_relative_to(target_dir.resolve()):
        raise ValueError("Invalid module name: path traversal detected")

    unloaded = module_loader.unload(module_name)
    file_removed = False
    if target_path.exists():
        target_path.unlink()
        file_removed = True

    logger.info("Uninstalled module %s (unloaded: %s, file_removed: %s)", module_name, unloaded, file_removed)
    return unloaded or file_removed



def list_modules() -> list[str]:
    target_dir = get_modules_path()
    if not target_dir.exists():
        return []
    return [p.stem for p in target_dir.glob("*.py")]


def module_path(module_name: str) -> Path:
    _check_safe_name(module_name)
    target_dir = get_modules_path()
    target_name = Path(module_name).stem
    target_path = (target_dir / f"{target_name}.py").resolve()
    if not target_path.is_relative_to(target_dir.resolve()):
        raise ValueError("Invalid module name: path traversal detected")
    return target_path


def load_all_modules() -> list[str]:
    target_dir = get_modules_path()
    target_dir.mkdir(parents=True, exist_ok=True)
    loaded: list[str] = []
    for path in target_dir.glob("*.py"):
        if path.name.startswith("__"):
            continue
        mod_name = path.stem
        try:
            raw_code, _ = read_file_safe(path)
            sec_report = SecurityScanner.scan(raw_code, filename=mod_name)
            if not sec_report.is_safe:
                logger.warning("Skipping loading unsafe external module %s: %s", mod_name, sec_report.blocked_reasons)
                continue

            adapted_code, report = AdapterRegistry.adapt_code(raw_code, filename=mod_name)
            path.write_text(adapted_code, encoding="utf-8")

            inst = module_loader.load_plugin_from_file(path, name_override=mod_name)
            if inst:
                loaded.append(mod_name)
        except Exception as exc:
            logger.error("Failed to load module %s: %s", mod_name, exc)
    return loaded



# Backward compatibility aliases
PLUGINS_PATH = MODULES_PATH
install_plugin_with_report = install_module_with_report
install_plugin = install_module
download_plugin_from_url = download_module_from_url
uninstall_plugin = uninstall_module
list_plugins = list_modules
plugin_path = module_path
load_all_plugins = load_all_modules
