from __future__ import annotations

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from userbot.core.config import settings, reload_settings, ensure_configuration


@pytest.mark.asyncio
async def test_e2e_first_run_flow_without_restart(tmp_path: Path, monkeypatch) -> None:
    # 1. Isolated directory without .env
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("API_ID", raising=False)
    monkeypatch.delenv("API_HASH", raising=False)
    monkeypatch.delenv("TG_API_ID", raising=False)
    monkeypatch.delenv("TG_API_HASH", raising=False)

    # Force settings reset
    settings.tg_api_id = None
    settings.tg_api_hash = None

    assert not (tmp_path / ".env").exists()
    assert settings.tg_api_id is None
    assert settings.tg_api_hash is None

    # 2. Simulate interactive setup wizard
    inputs = iter(["87654321", "hash_string_123456"])
    with patch("builtins.input", lambda prompt: next(inputs)):
        st = ensure_configuration(interactive=True)

    # 3. Verify .env file creation
    env_file = tmp_path / ".env"
    assert env_file.exists()
    content = env_file.read_text(encoding="utf-8")
    assert "API_ID=87654321" in content
    assert "API_HASH=hash_string_123456" in content

    # 4. Verify in-memory settings object contains values BEFORE creating UserbotClient
    assert settings.tg_api_id == 87654321
    assert settings.tg_api_hash == "hash_string_123456"
    assert st.tg_api_id == 87654321
    assert st.tg_api_hash == "hash_string_123456"

    # 5. Verify UserbotClient initialization succeeds without throwing missing credentials exception
    from userbot.core.client import UserbotClient
    with patch("telethon.TelegramClient.__init__", return_value=None):
        client = UserbotClient()
        assert client is not None
