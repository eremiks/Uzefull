from __future__ import annotations

import pytest
from pathlib import Path
from unittest.mock import patch

from userbot.core.config import BotSettings, ensure_configuration, reload_settings


def _clear_env(monkeypatch):
    for key in ["API_ID", "API_HASH", "TG_API_ID", "TG_API_HASH"]:
        monkeypatch.delenv(key, raising=False)


def test_reload_settings_with_env(tmp_path: Path, monkeypatch) -> None:
    _clear_env(monkeypatch)
    env_file = tmp_path / ".env"
    env_file.write_text("API_ID=99999\nAPI_HASH=test_hash_123\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    st = reload_settings()
    assert st.tg_api_id == 99999
    assert st.tg_api_hash == "test_hash_123"


def test_ensure_configuration_non_interactive_exit(tmp_path: Path, monkeypatch) -> None:
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    # Force empty settings
    st = reload_settings()
    st.tg_api_id = None
    st.tg_api_hash = None

    with pytest.raises(SystemExit) as exc_info:
        ensure_configuration(interactive=False)

    assert exc_info.value.code == 1


def test_ensure_configuration_interactive_wizard(tmp_path: Path, monkeypatch) -> None:
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    st = reload_settings()
    st.tg_api_id = None
    st.tg_api_hash = None

    user_inputs = iter(["12345678", "my_valid_api_hash_str"])

    with patch("builtins.input", lambda prompt: next(user_inputs)):
        st = ensure_configuration(interactive=True)

    assert st.tg_api_id == 12345678
    assert st.tg_api_hash == "my_valid_api_hash_str"

    # Verify .env file was created
    dot_env = tmp_path / ".env"
    assert dot_env.exists()
    content = dot_env.read_text(encoding="utf-8")
    assert "API_ID=12345678" in content
    assert "API_HASH=my_valid_api_hash_str" in content

