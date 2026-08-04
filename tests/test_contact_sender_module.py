from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock
from pathlib import Path

from ContactSender import ContactSenderModule, CampaignConfig, StorageManager, CampaignState
from userbot.core.modules import install_module_with_report, uninstall_module, list_modules


def test_contact_sender_atomic_storage(tmp_path: Path) -> None:
    storage = StorageManager(tmp_path)

    # Load default data
    tmps, hist, cfg, resume = storage.load_data()
    assert len(tmps) == 3

    # Export persistent dict and save atomically
    state = CampaignState()
    state.reset("CMP-999", "All Contacts", 50)
    state.processed = 12
    state.sent = 10
    state.failed = 2

    resume_dict = state.export_persistent_dict([1001, 1002, 1003])
    storage.save_data(tmps, hist, cfg, resume_dict)

    assert storage.data_file.exists()
    assert not storage.data_file.with_suffix(".json.tmp").exists()

    # Reload & verify recovery
    _, _, _, recovered_resume = storage.load_data()
    assert recovered_resume["campaign_id"] == "CMP-999"
    assert recovered_resume["processed_count"] == 12
    assert recovered_resume["processed_user_ids"] == [1001, 1002, 1003]


def test_campaign_state_restore_from_resume() -> None:
    resume_data = {
        "campaign_id": "CMP-888",
        "current_mode": "Mutual Contacts Only",
        "processed_count": 87,
        "sent_count": 80,
        "failed_count": 2,
        "skipped_count": 5,
        "last_processed_user_id": "998901234567",
        "start_time": "2026-08-03 20:00:00",
        "current_template_id": 2,
    }

    state = CampaignState()
    state.restore_from_resume(resume_data, total=200)

    assert state.is_running is True
    assert state.processed == 87
    assert state.sent == 80
    assert state.remaining == 113
    assert state.progress_pct == 43.5


@pytest.mark.asyncio
async def test_contact_sender_module_commands() -> None:
    src_file = Path("ContactSender.py").resolve()
    assert src_file.exists()

    _, report = install_module_with_report(str(src_file), module_name="ContactSender")
    assert report.name == "ContactSender"
    assert "sendall" in report.commands
    assert "sendmutual" in report.commands
    assert "resume" in report.commands
    assert "sendreset" in report.commands
    assert "status" in report.commands

    assert "ContactSender" in list_modules()

    uninstall_module("ContactSender")
