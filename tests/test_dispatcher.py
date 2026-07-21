import pytest

from userbot.core.dispatcher import CommandRegistry, CommandMetadata, command, registry


def test_command_registration() -> None:
    @command("test", aliases=["t"], description="Test command")
    async def test_command(event, *args):
        return "ok"

    metadata = registry.get_metadata("test")

    assert metadata is not None
    assert metadata.name == "test"
    assert metadata.description == "Test command"
    assert registry.get("t") is test_command
