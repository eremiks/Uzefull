import pytest
from userbot.modules.alive import AliveModule
from userbot.modules.ping import PingModule
from userbot.modules.help import HelpModule
from userbot.modules.json_tool import JsonModule
from userbot.core.dispatcher import registry


def test_alive_module() -> None:
    mod = AliveModule()
    assert mod.name == "Alive"
    mod.setup()
    assert "alive" in mod.commands
    assert registry.get("alive") is not None
    mod.teardown()
    assert registry.get("alive") is None


def test_ping_module() -> None:
    mod = PingModule()
    assert mod.name == "Ping"
    mod.setup()
    assert "ping" in mod.commands
    assert registry.get("ping") is not None
    mod.teardown()
    assert registry.get("ping") is None


def test_help_module() -> None:
    mod = HelpModule()
    assert mod.name == "Help"
    mod.setup()
    assert "help" in mod.commands
    mod.teardown()


def test_json_module() -> None:
    mod = JsonModule()
    assert mod.name == "JSON"
    mod.setup()
    assert "json" in mod.commands
    mod.teardown()
