from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock
from pathlib import Path

from FileControl import EncodingDetector, FormatConverter, ArchiveService, FileControlModule
from userbot.core.modules import install_module_with_report, uninstall_module, list_modules


def test_file_control_encoding_detector() -> None:
    enc, text = EncodingDetector.detect(b"\xef\xbb\xbfhello world")
    assert enc == "UTF-8-BOM"
    assert text == "hello world"

    enc2, text2 = EncodingDetector.detect(b"plain ascii text")
    assert "UTF-8" in enc2 or "ASCII" in enc2
    assert text2 == "plain ascii text"


def test_file_control_format_converter() -> None:
    json_text = '{"name": "Uzefull", "type": "userbot"}'
    converted_csv = FormatConverter.convert(json_text, "json", "csv")
    assert "name" in converted_csv and "Uzefull" in converted_csv

    converted_html = FormatConverter.convert("hello", "txt", "html")
    assert "<html>" in converted_html and "hello" in converted_html


def test_file_control_archive_service() -> None:
    arch_name, zip_bytes = ArchiveService.create_zip([("test.txt", b"hello zip")], "test.zip")
    assert arch_name == "test.zip"
    extracted = ArchiveService.extract_zip(zip_bytes)
    assert len(extracted) == 1
    assert extracted[0][0] == "test.txt"
    assert extracted[0][1] == b"hello zip"


@pytest.mark.asyncio
async def test_file_control_standalone_module_loading(tmp_path: Path) -> None:
    src_file = Path("FileControl.py").resolve()
    assert src_file.exists()

    # Install standalone module
    _, report = install_module_with_report(str(src_file), module_name="FileControl")
    assert report.name == "FileControl"
    assert "oc" in report.commands
    assert "yp" in report.commands
    assert "th" in report.commands
    assert "cn" in report.commands
    assert "zip" in report.commands
    assert "unz" in report.commands
    assert "fi" in report.commands

    assert "FileControl" in list_modules()

    # Cleanup
    uninstall_module("FileControl")
