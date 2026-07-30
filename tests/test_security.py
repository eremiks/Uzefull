import pytest
from userbot.core.config import settings
from userbot.core import security


def test_security_is_owner(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "bot_owner_id", 12345)
    assert security.is_owner(12345) is True
    assert security.is_owner(54321) is False


def test_security_has_sudo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "bot_owner_id", 100)
    assert security.has_sudo(100) is True
    assert security.has_sudo(200, sudo_ids=[200, 300]) is True
    assert security.has_sudo(400, sudo_ids=[200, 300]) is False
