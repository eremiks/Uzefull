from __future__ import annotations

import json
import pytest
from unittest.mock import AsyncMock, MagicMock
from pathlib import Path

from DriverSearch import SecurityManager, EncryptedFileDriverProvider, ImportPipeline, DriverSearchModule
from userbot.core.modules import install_module_with_report, uninstall_module, list_modules


SAMPLE_DATA = [
    {
        "name": "Azizbek Toshmatov",
        "phone": "+998901234567",
        "truck_number": "30A123AA",
        "truck_model": "MAN TGX",
        "trailer_number": "30AA456",
        "trailer_type": "Curtainsider",
        "order_count": 148,
        "status": "Active",
    },
    {
        "name": "Rustam Umarov",
        "phone": "+998971112233",
        "truck_number": "70D444DD",
        "truck_model": "Actros",
        "trailer_number": "70DD999",
        "trailer_type": "Flatbed",
        "order_count": 12,
        "status": "Blocked",
    },
]


def test_driver_search_security_manager() -> None:
    pwd = "secretpassword"
    encrypted = SecurityManager.encrypt_data(SAMPLE_DATA, pwd)
    assert encrypted.startswith(b"UDB1")

    decrypted = SecurityManager.decrypt_data(encrypted, pwd)
    assert len(decrypted) == 2
    assert decrypted[0]["name"] == "Azizbek Toshmatov"

    with pytest.raises(ValueError):
        SecurityManager.decrypt_data(encrypted, "wrongpassword")


def test_driver_import_pipeline_csv_mapping() -> None:
    csv_text = "full_name,phone_number,vehicle_number,trailer_id,orders\nAzizbek Toshmatov,+998901234567,30A123AA,30AA456,148\n"
    meta_c, recs_c, detected, raw_h = ImportPipeline.parse_file(csv_text.encode("utf-8"), "drivers.csv")
    assert len(recs_c) == 1
    assert recs_c[0]["name"] == "Azizbek Toshmatov"
    assert recs_c[0]["phone"] == "+998901234567"
    assert recs_c[0]["truck_number"] == "30A123AA"
    assert recs_c[0]["order_count"] == 148
    assert "full_name" in detected
    assert "full_name" in raw_h


def test_driver_import_missing_name_fails() -> None:
    csv_bad = "age,city,notes\n30,Tashkent,Driver note\n"
    with pytest.raises(ValueError, match="Required driver name column could not be detected"):
        ImportPipeline.parse_file(csv_bad.encode("utf-8"), "bad.csv")


def test_driver_provider_search_and_stats(tmp_path: Path) -> None:
    udb_file = tmp_path / "drivers.udb"
    pwd = "testpassword"
    udb_file.write_bytes(SecurityManager.encrypt_data(SAMPLE_DATA, pwd))

    provider = EncryptedFileDriverProvider(udb_file)
    assert provider.is_unlocked() is False

    with pytest.raises(PermissionError):
        provider.search("Aziz")

    count = provider.unlock(pwd)
    assert count == 2
    assert provider.is_unlocked() is True

    # Search tests
    res_name = provider.search("Aziz")
    assert len(res_name) == 1
    assert res_name[0]["name"] == "Azizbek Toshmatov"

    # Random test
    rand_driver = provider.get_random()
    assert rand_driver is not None
    assert "name" in rand_driver
    assert rand_driver["name"] in {"Azizbek Toshmatov", "Rustam Umarov"}

    # Top tests
    top = provider.get_top(1)
    assert len(top) == 1
    assert top[0]["name"] == "Azizbek Toshmatov"

    provider.lock()
    assert provider.is_unlocked() is False


@pytest.mark.asyncio
async def test_driver_search_module_reset_clr(tmp_path: Path) -> None:
    mod = DriverSearchModule()
    mod.db_file = tmp_path / "drivers.udb"
    mod.provider = EncryptedFileDriverProvider(mod.db_file)

    mod.provider.load_direct({"version": "TEST"}, SAMPLE_DATA)
    mod.db_file.write_bytes(b"UDB1_dummy_encrypted_data")
    assert mod.provider.is_unlocked() is True
    assert mod.db_file.exists() is True

    mock_event = AsyncMock()
    await mod.clr_cmd(mock_event)

    assert mod.provider.is_unlocked() is False
    assert mod.db_file.exists() is False


@pytest.mark.asyncio
async def test_driver_search_module_loading() -> None:
    src_file = Path("DriverSearch.py").resolve()
    assert src_file.exists()

    _, report = install_module_with_report(str(src_file), module_name="DriverSearch")
    assert report.name == "DriverSearch"
    assert "ds" in report.commands
    assert "imp" in report.commands
    assert "clr" in report.commands
    assert "unlock" in report.commands

    assert "DriverSearch" in list_modules()

    uninstall_module("DriverSearch")
