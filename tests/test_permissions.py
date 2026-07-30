import pytest
from userbot.core.config import settings
from userbot.core import permissions


def test_is_owner(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "bot_owner_id", 12345)
    assert permissions.is_owner(12345) is True
    assert permissions.is_owner(67890) is False


def test_is_sudo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "bot_owner_id", 12345)
    monkeypatch.setattr(settings, "sudo_user_ids", [9999])
    
    assert permissions.is_sudo(12345) is True
    assert permissions.is_sudo(9999) is True
    assert permissions.is_sudo(1111) is False


def test_is_whitelisted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "whitelist_user_ids", [10, 20])
    assert permissions.is_whitelisted(10) is True
    assert permissions.is_whitelisted(30) is False

    monkeypatch.setattr(settings, "whitelist_user_ids", None)
    assert permissions.is_whitelisted(999) is True


def test_is_blacklisted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "blacklist_user_ids", [666])
    assert permissions.is_blacklisted(666) is True
    assert permissions.is_blacklisted(777) is False


def test_has_permission(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "bot_owner_id", 100)
    monkeypatch.setattr(settings, "sudo_user_ids", [200])
    monkeypatch.setattr(settings, "whitelist_user_ids", [300])
    monkeypatch.setattr(settings, "blacklist_user_ids", [400])

    # Blacklisted user gets False regardless of level
    assert permissions.has_permission(400, "owner") is False

    # Owner level
    assert permissions.has_permission(100, "owner") is True
    assert permissions.has_permission(200, "owner") is False

    # Sudo level
    assert permissions.has_permission(100, "sudo") is True
    assert permissions.has_permission(200, "sudo") is True
    assert permissions.has_permission(300, "sudo") is False

    # Member level
    assert permissions.has_permission(300, "member") is True

    # Default level
    assert permissions.has_permission(500, "general") is True
