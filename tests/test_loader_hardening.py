from __future__ import annotations

import pytest
from pathlib import Path

from userbot.adapters.registry import AdapterRegistry
from userbot.core.loader import module_loader
from userbot.core.modules import uninstall_module, list_modules


def test_loader_hardening_helper_classes_ignored(tmp_path: Path) -> None:
    code = '''from __future__ import annotations
from userbot.modules.base import BaseModule
from userbot.core.dispatcher import command

class WeatherService:
    pass

class WeatherFormatter:
    pass

class CacheStorage:
    pass

class WeatherModule(BaseModule):
    name = "Weather"
    version = "1.0"
    author = "rmx"
    description = "Weather module"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("havo", description="Weather command")
    async def havo_cmd(self, event, *args):
        pass
'''
    mod_file = tmp_path / "Weather.py"
    mod_file.write_text(code, encoding="utf-8")

    # 1. Test AST inspection
    report = AdapterRegistry.inspect_code(code, filename="Weather.py")
    assert report.status == "Compatible"
    assert report.name == "Weather"
    assert "havo" in report.commands

    # 2. Test File Loading
    instance = module_loader.load_plugin_from_file(mod_file, name_override="Weather")
    assert instance is not None
    assert instance.name == "Weather"
    assert "havo" in instance.commands

    uninstall_module("Weather")


def test_loader_hardening_nested_classes(tmp_path: Path) -> None:
    code = '''from __future__ import annotations
from userbot.modules.base import BaseModule
from userbot.core.dispatcher import command

class Container:
    class NestedHelper:
        pass

class NestedModule(BaseModule):
    name = "Nested"
    version = "1.0"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("nest", description="Nested command")
    async def nest_cmd(self, event, *args):
        pass
'''
    mod_file = tmp_path / "Nested.py"
    mod_file.write_text(code, encoding="utf-8")

    report = AdapterRegistry.inspect_code(code, filename="Nested.py")
    assert report.status == "Compatible"
    assert report.name == "Nested"

    instance = module_loader.load_plugin_from_file(mod_file, name_override="Nested")
    assert instance is not None
    assert instance.name == "Nested"

    uninstall_module("Nested")


def test_loader_hardening_no_base_module(tmp_path: Path) -> None:
    code = '''class StandaloneUtility:
    def do_something(self):
        pass
'''
    mod_file = tmp_path / "NoModule.py"
    mod_file.write_text(code, encoding="utf-8")

    report = AdapterRegistry.inspect_code(code, filename="NoModule.py")
    assert report.status == "Incompatible"
    assert "BaseModule not found" in report.details

    instance = module_loader.load_plugin_from_file(mod_file, name_override="NoModule")
    assert instance is None


def test_loader_hardening_syntax_error(tmp_path: Path) -> None:
    code = '''def broken_function(:
    invalid syntax here
'''
    mod_file = tmp_path / "Broken.py"
    mod_file.write_text(code, encoding="utf-8")

    report = AdapterRegistry.inspect_code(code, filename="Broken.py")
    assert report.status == "Incompatible"
    assert "Syntax error" in report.details

    instance = module_loader.load_plugin_from_file(mod_file, name_override="Broken")
    assert instance is None


def test_loader_hardening_zero_commands(tmp_path: Path) -> None:
    code = '''from userbot.modules.base import BaseModule

class QuietModule(BaseModule):
    name = "Quiet"
    version = "1.0"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass
'''
    mod_file = tmp_path / "Quiet.py"
    mod_file.write_text(code, encoding="utf-8")

    report = AdapterRegistry.inspect_code(code, filename="Quiet.py")
    assert report.status == "Compatible"
    assert len(report.commands) == 0

    instance = module_loader.load_plugin_from_file(mod_file, name_override="Quiet")
    assert instance is not None
    assert len(instance.commands) == 0

    uninstall_module("Quiet")
