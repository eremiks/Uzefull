from __future__ import annotations

import io
import os
import re
import json
import csv
import zipfile
import mimetypes
from pathlib import Path
from typing import Any, Optional, Dict
from telethon import events

from userbot.modules.base import BaseModule
from userbot.core.dispatcher import command, respond
from userbot.core.logger import logger


# ============================================================================
# Helper Services
# ============================================================================

class EncodingDetector:
    """Detects text encodings and handles BOM stripping."""

    @staticmethod
    def detect(data: bytes) -> tuple[str, str]:
        if data.startswith(b"\xef\xbb\xbf"):
            return "UTF-8-BOM", data[3:].decode("utf-8", errors="replace")
        if data.startswith(b"\xff\xfe"):
            return "UTF-16-LE", data[2:].decode("utf-16-le", errors="replace")
        if data.startswith(b"\xfe\xff"):
            return "UTF-16-BE", data[2:].decode("utf-16-be", errors="replace")

        for enc in ["utf-8", "latin-1", "cp1252", "ascii"]:
            try:
                decoded = data.decode(enc)
                return enc.upper(), decoded
            except UnicodeDecodeError:
                continue

        return "UTF-8 (Fallback)", data.decode("utf-8", errors="replace")


class FormatConverter:
    """Extensible converter supporting JSON, YAML, CSV, INI, TOML, TXT, HTML, MD, XML."""

    SUPPORTED_FORMATS = {"txt", "py", "json", "csv", "xml", "html", "md", "yaml", "yml", "ini", "toml"}

    @classmethod
    def convert(cls, content: str, src_ext: str, target_ext: str) -> str:
        src_ext = src_ext.lstrip(".").lower()
        target_ext = target_ext.lstrip(".").lower()

        if target_ext not in cls.SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported target format: `{target_ext}`. Supported: {', '.join(sorted(cls.SUPPORTED_FORMATS))}")

        # Parse source into Python dict/list structure if structured data
        parsed_data: Any = None
        if src_ext in {"json"}:
            try:
                parsed_data = json.loads(content)
            except Exception as e:
                raise ValueError(f"Failed to parse source JSON: {e}")

        elif src_ext in {"yaml", "yml"}:
            parsed_data = cls._parse_simple_yaml(content)

        elif src_ext in {"ini", "toml"}:
            parsed_data = cls._parse_key_value(content)

        elif src_ext in {"csv"}:
            parsed_data = cls._parse_csv(content)

        # Output formatting based on target_ext
        if target_ext in {"json"}:
            if parsed_data is not None:
                return json.dumps(parsed_data, indent=2, ensure_ascii=False)
            return json.dumps({"content": content}, indent=2)

        elif target_ext in {"yaml", "yml"}:
            if isinstance(parsed_data, dict):
                return cls._to_simple_yaml(parsed_data)
            return f"content: |\n  " + content.replace("\n", "\n  ")

        elif target_ext in {"csv"}:
            if isinstance(parsed_data, list) and all(isinstance(x, dict) for x in parsed_data):
                return cls._to_csv(parsed_data)
            elif isinstance(parsed_data, dict):
                return cls._to_csv([parsed_data])
            return "line,content\n" + "\n".join(f'{i+1},"{line}"' for i, line in enumerate(content.splitlines()))

        elif target_ext in {"html"}:
            escaped = content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            return f"<!DOCTYPE html>\n<html>\n<head><title>Converted</title></head>\n<body>\n<pre>{escaped}</pre>\n</body>\n</html>"

        elif target_ext in {"md"}:
            return f"# Converted File\n\n```{src_ext}\n{content}\n```"

        elif target_ext in {"xml"}:
            return f"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<root>\n  <content><![CDATA[{content}]]></content>\n</root>"

        # Plain text / code formats
        return content

    @staticmethod
    def _parse_simple_yaml(text: str) -> dict[str, str]:
        res = {}
        for line in text.splitlines():
            if ":" in line and not line.strip().startswith("#"):
                k, v = line.split(":", 1)
                res[k.strip()] = v.strip().strip("\"'")
        return res

    @staticmethod
    def _to_simple_yaml(data: dict[str, Any]) -> str:
        lines = []
        for k, v in data.items():
            lines.append(f"{k}: {v}")
        return "\n".join(lines)

    @staticmethod
    def _parse_key_value(text: str) -> dict[str, str]:
        res = {}
        for line in text.splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                res[k.strip()] = v.strip().strip("\"'")
        return res

    @staticmethod
    def _parse_csv(text: str) -> list[dict[str, str]]:
        reader = csv.DictReader(io.StringIO(text))
        return list(reader)

    @staticmethod
    def _to_csv(data: list[dict[str, Any]]) -> str:
        if not data:
            return ""
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=list(data[0].keys()))
        writer.writeheader()
        writer.writerows(data)
        return output.getvalue()


class ArchiveService:
    """ZIP creation and extraction service."""

    @staticmethod
    def create_zip(files: list[tuple[str, bytes]], archive_name: str = "archive.zip") -> tuple[str, bytes]:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for fname, content in files:
                zf.writestr(fname, content)
        buffer.seek(0)
        return archive_name, buffer.getvalue()

    @staticmethod
    def extract_zip(data: bytes) -> list[tuple[str, bytes]]:
        extracted = []
        buffer = io.BytesIO(data)
        with zipfile.ZipFile(buffer, "r") as zf:
            for info in zf.infolist():
                if not info.is_dir():
                    extracted.append((info.filename, zf.read(info.filename)))
        return extracted


# ============================================================================
# Main FileControl Module
# ============================================================================

class FileControlModule(BaseModule):
    name = "FileControl"
    version = "1.0"
    author = "Uzefull Team"
    description = "Standard file manipulation module for UzefullTG"

    def __init__(self) -> None:
        super().__init__()
        self.active_sessions: Dict[int, Dict[str, Any]] = {}  # chat_id -> file session metadata

    def on_load(self) -> None:
        logger.info("FileControl module initialized successfully.")

    def on_unload(self) -> None:
        self.active_sessions.clear()

    @command("oc", description="Open file contents and display editable text", usage=".oc (in reply to file)")
    async def oc_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        reply = await self._get_reply_file(event)
        if not reply or not reply.media:
            await respond(event, "❌ **Missing reply.** Reply to a file to open it.")
            return

        doc_name = getattr(reply.file, "name", None) or "document.txt"
        file_size = getattr(reply.file, "size", 0)

        if file_size > 5 * 1024 * 1024:  # 5MB limit for inline text display
            await respond(event, "❌ **File too large.** Display size limit is 5MB.")
            return

        buffer = io.BytesIO()
        await reply.download_media(file=buffer)
        raw_bytes = buffer.getvalue()

        enc, text_content = EncodingDetector.detect(raw_bytes)
        ext = Path(doc_name).suffix.lstrip(".") or "txt"

        self.active_sessions[event.chat_id] = {
            "name": doc_name,
            "ext": ext,
            "encoding": enc,
            "raw_bytes": raw_bytes,
            "content": text_content,
        }

        lines_count = len(text_content.splitlines())
        preview_text = text_content[:3000] + ("\n... (truncated)" if len(text_content) > 3000 else "")

        output = (
            f"📄 **Opened File:** `{doc_name}`\n"
            f"• **Encoding:** `{enc}`\n"
            f"• **Lines:** `{lines_count}`\n\n"
            f"```{ext}\n{preview_text}\n```\n\n"
            f"💡 *Reply to this message with edited text and type `.yp` to save.*"
        )
        await respond(event, output)

    @command("yp", description="Save/close file from text reply", usage=".yp [extension]")
    async def yp_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        session = self.active_sessions.get(event.chat_id)
        reply = await event.get_reply_message() if getattr(event, "is_reply", False) else None

        text_to_save = ""
        target_ext = args[0] if args else (session["ext"] if session else "txt")

        if reply and reply.text:
            text_to_save = reply.text
        elif session and "content" in session:
            text_to_save = session["content"]
        else:
            await respond(event, "❌ **No content to save.** Reply to text or open a file with `.oc` first.")
            return

        base_name = Path(session["name"]).stem if session else "file"
        file_name = f"{base_name}.{target_ext.lstrip('.')}"

        out_buffer = io.BytesIO(text_to_save.encode("utf-8"))
        out_buffer.name = file_name

        await respond(event, f"💾 **Saving file `{file_name}`...**")
        client = getattr(event, "client", None)
        if client:
            await client.send_file(event.chat_id, file=out_buffer, caption=f"📄 **Saved File:** `{file_name}`")

    @command("th", description="Rename file", usage=".th <new_name.ext>")
    async def th_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await respond(event, "Usage: `.th <new_name.ext>` (in reply to a file)")
            return

        new_name = args[0]
        reply = await self._get_reply_file(event)
        if not reply or not reply.media:
            await respond(event, "❌ **Missing reply.** Reply to a file to rename it.")
            return

        buffer = io.BytesIO()
        await reply.download_media(file=buffer)
        buffer.name = new_name

        await respond(event, f"✏️ **Renaming to `{new_name}`...**")
        client = getattr(event, "client", None)
        if client:
            await client.send_file(event.chat_id, file=buffer, caption=f"✅ **Renamed File:** `{new_name}`")

    @command("cn", description="Convert file format", usage=".cn <target_format>")
    async def cn_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await respond(event, f"Usage: `.cn <target_format>`\nSupported: `{', '.join(sorted(FormatConverter.SUPPORTED_FORMATS))}`")
            return

        target_ext = args[0].lower().lstrip(".")
        reply = await self._get_reply_file(event)
        if not reply or not reply.media:
            await respond(event, "❌ **Missing reply.** Reply to a file to convert it.")
            return

        doc_name = getattr(reply.file, "name", None) or "file.txt"
        src_ext = Path(doc_name).suffix.lstrip(".") or "txt"

        buffer = io.BytesIO()
        await reply.download_media(file=buffer)
        enc, content = EncodingDetector.detect(buffer.getvalue())

        try:
            converted_text = FormatConverter.convert(content, src_ext, target_ext)
            new_filename = f"{Path(doc_name).stem}.{target_ext}"
            out_buffer = io.BytesIO(converted_text.encode("utf-8"))
            out_buffer.name = new_filename

            client = getattr(event, "client", None)
            if client:
                await client.send_file(
                    event.chat_id,
                    file=out_buffer,
                    caption=f"🔄 **Converted File:** `{doc_name}` ➡️ `{new_filename}`"
                )
        except Exception as exc:
            await respond(event, f"❌ **Conversion Error:** `{exc}`")

    @command("zip", description="Create ZIP archive", usage=".zip [archive_name.zip]")
    async def zip_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        reply = await self._get_reply_file(event)
        if not reply or not reply.media:
            await respond(event, "❌ **Missing reply.** Reply to a file to create a ZIP archive.")
            return

        doc_name = getattr(reply.file, "name", None) or "file.bin"
        archive_name = args[0] if args else f"{Path(doc_name).stem}.zip"
        if not archive_name.endswith(".zip"):
            archive_name += ".zip"

        buffer = io.BytesIO()
        await reply.download_media(file=buffer)

        out_name, zip_bytes = ArchiveService.create_zip([(doc_name, buffer.getvalue())], archive_name=archive_name)
        out_buffer = io.BytesIO(zip_bytes)
        out_buffer.name = out_name

        client = getattr(event, "client", None)
        if client:
            await client.send_file(event.chat_id, file=out_buffer, caption=f"📦 **Created ZIP Archive:** `{out_name}`")

    @command("unz", description="Extract ZIP archive", usage=".unz (in reply to zip file)")
    async def unz_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        reply = await self._get_reply_file(event)
        if not reply or not reply.media:
            await respond(event, "❌ **Missing reply.** Reply to a `.zip` archive to extract it.")
            return

        doc_name = getattr(reply.file, "name", None) or "archive.zip"
        if not doc_name.endswith(".zip"):
            await respond(event, "❌ **Invalid archive.** Target file must be a `.zip` archive.")
            return

        buffer = io.BytesIO()
        await reply.download_media(file=buffer)

        try:
            extracted = ArchiveService.extract_zip(buffer.getvalue())
            if not extracted:
                await respond(event, "ℹ️ **Archive is empty.**")
                return

            client = getattr(event, "client", None)
            if client:
                await respond(event, f"📂 **Extracting {len(extracted)} file(s)...**")
                for fname, content in extracted[:10]:  # Limit to 10 files max to prevent spam
                    f_buf = io.BytesIO(content)
                    f_buf.name = fname
                    await client.send_file(event.chat_id, file=f_buf, caption=f"📄 **Extracted:** `{fname}`")
        except Exception as exc:
            await respond(event, f"❌ **Invalid archive or extraction error:** `{exc}`")

    @command("fi", description="Display file information", usage=".fi (in reply to file)")
    async def fi_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        reply = await self._get_reply_file(event)
        if not reply or not reply.media:
            await respond(event, "❌ **Missing reply.** Reply to a file to view information.")
            return

        doc_name = getattr(reply.file, "name", None) or "unknown_file"
        file_size = getattr(reply.file, "size", 0)
        mime_type = getattr(reply.file, "mime_type", None) or mimetypes.guess_type(doc_name)[0] or "application/octet-stream"
        ext = Path(doc_name).suffix or "None"

        buffer = io.BytesIO()
        await reply.download_media(file=buffer)
        raw_bytes = buffer.getvalue()

        enc, text_content = EncodingDetector.detect(raw_bytes)
        lines_count = len(text_content.splitlines()) if raw_bytes else 0

        # Human-readable size formatting
        size_str = f"{file_size} bytes"
        if file_size >= 1024 * 1024:
            size_str = f"{file_size / (1024*1024):.2f} MB ({file_size:,} bytes)"
        elif file_size >= 1024:
            size_str = f"{file_size / 1024:.2f} KB ({file_size:,} bytes)"

        output = (
            f"ℹ️ **File Information**\n\n"
            f"• **Filename:** `{doc_name}`\n"
            f"• **Extension:** `{ext}`\n"
            f"• **Size:** `{size_str}`\n"
            f"• **MIME Type:** `{mime_type}`\n"
            f"• **Encoding:** `{enc}`\n"
            f"• **Lines:** `{lines_count}`"
        )
        await respond(event, output)

    @staticmethod
    async def _get_reply_file(event: events.NewMessage.Event) -> Any:
        if getattr(event, "is_reply", False):
            get_reply = getattr(event, "get_reply_message", None)
            if callable(get_reply):
                res = get_reply()
                return (await res) if hasattr(res, "__await__") else res
        return None


# Standalone module registration shim
FileControl = FileControlModule
