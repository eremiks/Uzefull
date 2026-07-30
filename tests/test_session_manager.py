import pytest
from pathlib import Path
from userbot.services.session_manager import SessionManager


def test_session_manager(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from userbot.core.config import settings
    monkeypatch.setattr(settings, "session_dir", str(tmp_path))

    sm = SessionManager()
    assert sm.list_sessions() == []

    p = sm.add_session("test_account")
    assert p.exists()
    assert p.name == "test_account.session"
    assert "test_account.session" in sm.list_sessions()

    assert sm.remove_session("test_account") is True
    assert sm.remove_session("non_existent") is False
    assert sm.list_sessions() == []
