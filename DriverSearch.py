from __future__ import annotations

import io
import os
import re
import json
import time
import random
import hashlib
import secrets
import csv
import zipfile
import xml.etree.ElementTree as ET
import mimetypes
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, List, Dict, Set
from telethon import events

from userbot.modules.base import BaseModule
from userbot.core.dispatcher import command, respond
from userbot.core.logger import logger

__author__ = "rmx"


# ============================================================================
# Security & Encryption Engine (.udb format - UDB1 spec)
# ============================================================================

class SecurityManager:
    """PBKDF2 HMAC SHA-256 Key Derivation & In-Memory Encryption Engine."""

    ITERATIONS = 100_000

    @classmethod
    def derive_key(cls, password: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, cls.ITERATIONS, 32)

    @classmethod
    def encrypt_database(cls, records: list[dict[str, Any]], password: str) -> bytes:
        meta = {
            "version": "UDB1",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "record_count": len(records),
        }
        payload = json.dumps({"metadata": meta, "records": records}, ensure_ascii=False).encode("utf-8")

        salt = secrets.token_bytes(16)
        iv = secrets.token_bytes(16)
        key = cls.derive_key(password, salt)

        keystream = bytearray()
        counter = 0
        while len(keystream) < len(payload):
            counter_bytes = counter.to_bytes(4, "big")
            block = hashlib.sha256(key + iv + counter_bytes).digest()
            keystream.extend(block)
            counter += 1

        cipher_bytes = bytes(p ^ k for p, k in zip(payload, keystream))
        mac = hashlib.sha256(key + cipher_bytes).digest()

        return b"UDB1" + salt + iv + mac + cipher_bytes

    @classmethod
    def decrypt_database(cls, raw_bytes: bytes, password: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        if not raw_bytes.startswith(b"UDB1") or len(raw_bytes) < 68:
            raise ValueError("Unsupported database format or corrupted file header.")

        salt = raw_bytes[4:20]
        iv = raw_bytes[20:36]
        mac = raw_bytes[36:68]
        cipher_bytes = raw_bytes[68:]

        key = cls.derive_key(password, salt)
        expected_mac = hashlib.sha256(key + cipher_bytes).digest()

        if not secrets.compare_digest(mac, expected_mac):
            raise ValueError("Wrong password or corrupted database file.")

        keystream = bytearray()
        counter = 0
        while len(keystream) < len(cipher_bytes):
            counter_bytes = counter.to_bytes(4, "big")
            block = hashlib.sha256(key + iv + counter_bytes).digest()
            keystream.extend(block)
            counter += 1

        plain_bytes = bytes(c ^ k for c, k in zip(cipher_bytes, keystream))

        try:
            parsed = json.loads(plain_bytes.decode("utf-8"))
            if isinstance(parsed, dict) and "records" in parsed:
                return parsed.get("metadata", {}), parsed.get("records", [])
            elif isinstance(parsed, list):
                return {"version": "UDB1"}, parsed
            return {}, []
        except Exception:
            raise ValueError("Decryption payload parsing failed.")

    encrypt_data = encrypt_database

    @classmethod
    def decrypt_data(cls, raw_bytes: bytes, password: str) -> list[dict[str, Any]]:
        _, records = cls.decrypt_database(raw_bytes, password)
        return records


# ============================================================================
# Multi-Format Import Pipeline (.xlsx, .csv, .json, .udb)
# ============================================================================

class ImportPipeline:
    """Parses .xlsx, .csv, .json, and .udb files into normalized driver records."""

    COLUMN_MAP = {
        "name": ["full_name", "fullname", "name", "fio", "f.i.o.", "фио", "driver", "имя", "водій", "driver name", "имя водителя", "фио водителя", "водитель"],
        "phone": ["phone", "phone_number", "phonenumber", "mobile", "tel", "telephone", "телефон", "номер", "номер телефона", "телефон водителя", "контакт"],
        "truck_number": ["truck_number", "truck", "truck_id", "plate", "vehicle_number", "гос номер", "авто", "машина", "номер авто", "номер машины", "госномер"],
        "truck_model": ["truck_model", "model", "truck model", "truck_type_name", "марка", "модель", "марка авто", "автомобиль"],
        "trailer_number": ["trailer_number", "trailer", "trailer_id", "trailer number", "прицеп", "номер прицепа", "гос номер прицепа"],
        "trailer_type": ["trailer_type", "type", "trailer type", "truck_type", "тип прицепа", "вид прицепа", "кузов"],
        "passport": ["passport_number", "passport", "passport_no", "паспорт", "номер паспорта", "паспортные данные"],
        "telegram_id": ["telegram_id", "tg_id", "tg id", "telegram", "телеграм", "tg"],
        "order_count": ["order_count", "orders", "trips", "рейсы", "заказы", "count", "количество рейсов", "число рейсов", "рейсов"],
        "status": ["status", "state", "статус", "состояние"],
    }

    @classmethod
    def parse_file(cls, raw_bytes: bytes, filename: str, password: Optional[str] = None) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, str], list[str]]:
        ext = Path(filename).suffix.lower().lstrip(".")

        if ext == "udb":
            if not password:
                raise ValueError("Password required to decrypt `.udb` database.")
            meta, records = SecurityManager.decrypt_database(raw_bytes, password)
            return meta, records, {"udb_encrypted": "all_fields"}, ["Encrypted UDB Payload"]

        elif ext == "json":
            try:
                data = json.loads(raw_bytes.decode("utf-8"))
                records_raw = data if isinstance(data, list) else data.get("records", [])
                if not records_raw:
                    raise ValueError("JSON file contains no driver records.")
                headers = list(records_raw[0].keys()) if isinstance(records_raw[0], dict) else []
                header_map, detected_map = cls._detect_mapping(headers)
                records = [cls._normalize_record(r, header_map) for r in records_raw if isinstance(r, dict)]
                meta = {"version": "JSON_IMPORT", "record_count": len(records), "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
                return meta, records, detected_map, headers
            except Exception as e:
                raise ValueError(f"Failed to parse JSON file: {e}")

        elif ext == "csv":
            try:
                text = raw_bytes.decode("utf-8", errors="replace")
                reader = csv.DictReader(io.StringIO(text))
                raw_records = list(reader)
                if not raw_records:
                    raise ValueError("CSV file is empty or missing headers.")
                headers = reader.fieldnames or list(raw_records[0].keys())
                header_map, detected_map = cls._detect_mapping(headers)
                records = [cls._normalize_record(r, header_map) for r in raw_records]
                meta = {"version": "CSV_IMPORT", "record_count": len(records), "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
                return meta, records, detected_map, headers
            except Exception as e:
                raise ValueError(f"Failed to parse CSV file: {e}")

        elif ext == "xlsx":
            try:
                raw_headers, rows = cls._parse_xlsx_raw(raw_bytes)
                if not raw_headers or not rows:
                    raise ValueError("Excel file is empty or missing headers.")
                header_map, detected_map = cls._detect_mapping(raw_headers)
                records = []
                for row_dict in rows:
                    records.append(cls._normalize_record(row_dict, header_map))
                meta = {"version": "XLSX_IMPORT", "record_count": len(records), "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
                return meta, records, detected_map, raw_headers
            except Exception as e:
                raise ValueError(f"Failed to parse Excel .xlsx spreadsheet: {e}")

        else:
            raise ValueError(f"Unsupported file format `.{ext}`. Supported: `.xlsx`, `.csv`, `.json`, `.udb`.")

    @classmethod
    def _detect_mapping(cls, raw_headers: list[str]) -> tuple[dict[str, str], dict[str, str]]:
        header_map: dict[str, str] = {}
        detected_map: dict[str, str] = {}

        for raw_h in raw_headers:
            if not raw_h:
                continue
            clean_h = str(raw_h).strip().lower().replace(" ", "_").replace("-", "_").replace(".", "_")

            matched_target = None
            for target_key, aliases in cls.COLUMN_MAP.items():
                if clean_h in [a.lower().replace(" ", "_").replace("-", "_").replace(".", "_") for a in aliases]:
                    matched_target = target_key
                    break

            if matched_target:
                header_map[str(raw_h).strip()] = matched_target
                detected_map[str(raw_h).strip()] = matched_target
            else:
                header_map[str(raw_h).strip()] = clean_h

        if "name" not in detected_map.values():
            for raw_h, mapped in header_map.items():
                if any(kw in raw_h.lower() for kw in ["fio", "name", "driver", "имя", "фио", "водій"]):
                    header_map[raw_h] = "name"
                    detected_map[raw_h] = "name"
                    break

        if "name" not in detected_map.values():
            headers_preview = ", ".join([f"`{h}`" for h in raw_headers if h])
            raise ValueError(f"Required driver name column could not be detected. Headers found: [{headers_preview}]")

        return header_map, detected_map

    @classmethod
    def _normalize_record(cls, row: dict[str, Any], header_map: dict[str, str]) -> dict[str, Any]:
        normalized: dict[str, Any] = {}
        for raw_k, v in row.items():
            if raw_k is None or v is None:
                continue
            str_v = str(v).strip()
            if not str_v:
                continue

            target_key = header_map.get(str(raw_k).strip(), str(raw_k).strip().lower())
            normalized[target_key] = str_v

        if "order_count" in normalized:
            try:
                normalized["order_count"] = int(re.sub(r"\D", "", str(normalized["order_count"])) or 0)
            except Exception:
                normalized["order_count"] = 0
        else:
            normalized["order_count"] = 0

        normalized.setdefault("status", "Active")
        return normalized

    @staticmethod
    def _col_letter_to_index(r_attr: str) -> int:
        letters = re.sub(r"[^A-Za-z]", "", r_attr).upper()
        idx = 0
        for char in letters:
            idx = idx * 26 + (ord(char) - ord('A') + 1)
        return idx - 1 if idx > 0 else 0

    @classmethod
    def _extract_cell_value(cls, cell: ET.Element, shared_strings: list[str]) -> str:
        t_attr = cell.attrib.get("t", "")

        # 1. Inline Strings (<c t="inlineStr"><is><t>Header</t></is></c>)
        if t_attr == "inlineStr":
            t_elem = cell.find(".//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
            if t_elem is not None and t_elem.text:
                return t_elem.text.strip()
            is_elem = cell.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}is")
            if is_elem is not None:
                return "".join(is_elem.itertext()).strip()

        # 2. Value element (<v>...</v>)
        v_elem = cell.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v")
        val_raw = v_elem.text.strip() if v_elem is not None and v_elem.text else ""

        if t_attr == "s":
            if val_raw.isdigit():
                idx = int(val_raw)
                if 0 <= idx < len(shared_strings):
                    return shared_strings[idx].strip()
            return val_raw

        if val_raw:
            return val_raw

        # 3. Fallback inner text
        t_fallback = cell.find(".//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
        if t_fallback is not None and t_fallback.text:
            return t_fallback.text.strip()

        return ""

    @classmethod
    def _parse_xlsx_raw(cls, raw_bytes: bytes) -> tuple[list[str], list[dict[str, Any]]]:
        """Pure Python OpenXML (.xlsx) parser supporting SharedStrings and InlineStr."""
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            shared_strings = []
            if "xl/sharedStrings.xml" in zf.namelist():
                ss_tree = ET.fromstring(zf.read("xl/sharedStrings.xml"))
                for si in ss_tree.findall("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}si"):
                    t = si.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
                    if t is not None and t.text:
                        shared_strings.append(t.text)
                    else:
                        t_parts = [elem.text for elem in si.findall(".//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t") if elem.text]
                        shared_strings.append("".join(t_parts))

            sheet_name = "xl/worksheets/sheet1.xml"
            if sheet_name not in zf.namelist():
                sheet_list = [n for n in zf.namelist() if n.startswith("xl/worksheets/sheet")]
                if not sheet_list:
                    return [], []
                sheet_name = sheet_list[0]

            sheet_tree = ET.fromstring(zf.read(sheet_name))
            rows_dict: dict[int, dict[int, str]] = {}

            for row_idx, row in enumerate(sheet_tree.findall(".//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row")):
                r_num_str = row.attrib.get("r", "")
                r_num = int(r_num_str) if r_num_str.isdigit() else row_idx + 1

                row_cells: dict[int, str] = {}
                for cell in row.findall("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c"):
                    r_attr = cell.attrib.get("r", "")
                    col_idx = cls._col_letter_to_index(r_attr) if r_attr else len(row_cells)
                    cell_val = cls._extract_cell_value(cell, shared_strings)
                    row_cells[col_idx] = cell_val

                if row_cells and any(row_cells.values()):
                    rows_dict[r_num] = row_cells

            if not rows_dict:
                return [], []

            sorted_rnums = sorted(rows_dict.keys())
            header_rnum = sorted_rnums[0]
            header_cells = rows_dict[header_rnum]

            max_col = max(header_cells.keys()) if header_cells else 0
            headers = [header_cells.get(i, "").strip() for i in range(max_col + 1)]

            record_dicts: list[dict[str, Any]] = []
            for rnum in sorted_rnums[1:]:
                row_cells = rows_dict[rnum]
                rec = {}
                for col_i, header_name in enumerate(headers):
                    if header_name and col_i in row_cells:
                        rec[header_name] = row_cells[col_i]
                if rec and any(rec.values()):
                    record_dicts.append(rec)

            return headers, record_dicts


# ============================================================================
# High Performance In-Memory Search Engine & Indexer
# ============================================================================

class SearchEngine:
    """Builds O(1) hash indexes for phone, truck, trailer, passport & Telegram ID."""

    def __init__(self, records: list[dict[str, Any]]) -> None:
        self.records = records
        self.index_phone: Dict[str, List[dict[str, Any]]] = {}
        self.index_truck: Dict[str, List[dict[str, Any]]] = {}
        self.index_trailer: Dict[str, List[dict[str, Any]]] = {}
        self.index_passport: Dict[str, List[dict[str, Any]]] = {}
        self.index_telegram: Dict[str, List[dict[str, Any]]] = {}
        self._build_indexes()

    def _build_indexes(self) -> None:
        for rec in self.records:
            if phone := rec.get("phone"):
                clean_p = re.sub(r"\D", "", str(phone))
                self.index_phone.setdefault(clean_p, []).append(rec)
            if truck := rec.get("truck_number"):
                self.index_truck.setdefault(str(truck).lower(), []).append(rec)
            if trailer := rec.get("trailer_number"):
                self.index_trailer.setdefault(str(trailer).lower(), []).append(rec)
            if passp := rec.get("passport"):
                self.index_passport.setdefault(str(passp).lower(), []).append(rec)
            if tgid := rec.get("telegram_id"):
                self.index_telegram.setdefault(str(tgid).lower(), []).append(rec)

    def search(self, query: str) -> list[dict[str, Any]]:
        q = query.strip().lower()
        clean_q = re.sub(r"\D", "", q)

        results: list[dict[str, Any]] = []
        seen_ids: Set[int] = set()

        def _add(item: dict[str, Any]) -> None:
            obj_id = id(item)
            if obj_id not in seen_ids:
                seen_ids.add(obj_id)
                results.append(item)

        # 1. Exact O(1) Index Lookups
        if clean_q and clean_q in self.index_phone:
            for item in self.index_phone[clean_q]:
                _add(item)
        if q in self.index_truck:
            for item in self.index_truck[q]:
                _add(item)
        if q in self.index_trailer:
            for item in self.index_trailer[q]:
                _add(item)
        if q in self.index_passport:
            for item in self.index_passport[q]:
                _add(item)
        if q in self.index_telegram:
            for item in self.index_telegram[q]:
                _add(item)

        if results:
            return results

        # 2. Substring & Partial Matching Loop
        for item in self.records:
            fields = [
                str(item.get("name", "")),
                str(item.get("phone", "")),
                str(item.get("truck_number", "")),
                str(item.get("trailer_number", "")),
                str(item.get("telegram_id", "")),
                str(item.get("passport", "")),
                str(item.get("truck_model", "")),
                str(item.get("trailer_type", "")),
            ]
            if any(q in f.lower() for f in fields if f):
                _add(item)

        return results


# ============================================================================
# Abstraction Layer: Database Provider
# ============================================================================

class IDriverDatabaseProvider(ABC):

    @abstractmethod
    def unlock(self, password: str) -> int:
        pass

    @abstractmethod
    def load_direct(self, meta: dict[str, Any], records: list[dict[str, Any]]) -> int:
        pass

    @abstractmethod
    def lock(self) -> None:
        pass

    @abstractmethod
    def is_unlocked(self) -> bool:
        pass

    @abstractmethod
    def search(self, query: str) -> list[dict[str, Any]]:
        pass

    @abstractmethod
    def get_top(self, limit: int = 5) -> list[dict[str, Any]]:
        pass

    @abstractmethod
    def get_random(self) -> Optional[dict[str, Any]]:
        pass

    @abstractmethod
    def get_stats(self) -> dict[str, Any]:
        pass

    @abstractmethod
    def get_metadata(self) -> dict[str, Any]:
        pass

    @abstractmethod
    def get_records(self) -> list[dict[str, Any]]:
        pass


class EncryptedFileDriverProvider(IDriverDatabaseProvider):
    """Local Encrypted File Database Provider (.udb) with in-memory caching."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._metadata: dict[str, Any] = {}
        self._search_engine: Optional[SearchEngine] = None
        self._memory_records: Optional[list[dict[str, Any]]] = None

    def unlock(self, password: str) -> int:
        if not self.db_path.exists():
            raise FileNotFoundError(f"Database file `{self.db_path.name}` not found. Import it using `.imp`.")

        raw_bytes = self.db_path.read_bytes()
        meta, records = SecurityManager.decrypt_database(raw_bytes, password)
        return self.load_direct(meta, records)

    def load_direct(self, meta: dict[str, Any], records: list[dict[str, Any]]) -> int:
        self._metadata = meta
        self._memory_records = records
        self._search_engine = SearchEngine(records)
        return len(records)

    def lock(self) -> None:
        if self._memory_records is not None:
            self._memory_records.clear()
            self._memory_records = None
        self._search_engine = None
        self._metadata.clear()

    def is_unlocked(self) -> bool:
        return self._memory_records is not None

    def get_records(self) -> list[dict[str, Any]]:
        return self._memory_records or []

    def _ensure_unlocked(self) -> SearchEngine:
        if self._search_engine is None or self._memory_records is None:
            raise PermissionError("Database is locked or empty. Reply to an `.xlsx`, `.csv`, `.json`, or `.udb` file with `.imp` to import.")
        return self._search_engine

    def search(self, query: str) -> list[dict[str, Any]]:
        engine = self._ensure_unlocked()
        return engine.search(query)

    def get_top(self, limit: int = 5) -> list[dict[str, Any]]:
        self._ensure_unlocked()
        records = self._memory_records or []
        sorted_recs = sorted(records, key=lambda x: int(x.get("order_count", 0)), reverse=True)
        return sorted_recs[:limit]

    def get_random(self) -> Optional[dict[str, Any]]:
        self._ensure_unlocked()
        records = self._memory_records or []
        return random.choice(records) if records else None

    def get_stats(self) -> dict[str, Any]:
        self._ensure_unlocked()
        records = self._memory_records or []

        total = len(records)
        blocked = sum(1 for x in records if str(x.get("status", "")).lower() == "blocked")
        verified = sum(1 for x in records if str(x.get("status", "")).lower() in {"verified", "active"})
        contacted = sum(1 for x in records if x.get("last_contact"))

        total_orders = sum(int(x.get("order_count", 0)) for x in records)
        avg_orders = round(total_orders / total, 1) if total > 0 else 0

        truck_types: dict[str, int] = {}
        for x in records:
            ttype = str(x.get("trailer_type", "Standard"))
            truck_types[ttype] = truck_types.get(ttype, 0) + 1

        return {
            "total_drivers": total,
            "blocked": blocked,
            "verified": verified,
            "contacted": contacted,
            "avg_orders": avg_orders,
            "truck_types": truck_types,
        }

    def get_metadata(self) -> dict[str, Any]:
        return self._metadata


# ============================================================================
# Formatter & UI
# ============================================================================

class DriverFormatter:
    """Renders driver cards, database info, and statistics into clean Telegram markdown."""

    @staticmethod
    def format_driver_card(driver: dict[str, Any]) -> str:
        name = driver.get("name", "Unknown Driver")
        phone = driver.get("phone", "N/A")
        truck = f"{driver.get('truck_number', 'N/A')} ({driver.get('truck_model', 'N/A')})"
        trailer = f"{driver.get('trailer_number', 'N/A')} ({driver.get('trailer_type', 'Standard')})"
        orders = driver.get("order_count", 0)
        status = driver.get("status", "Active")
        status_icon = "🟢" if status.lower() in {"active", "verified"} else "🔴"

        out = (
            f"👤 **Name:** `{name}`\n"
            f"📞 **Phone:** `{phone}`\n"
            f"🚛 **Truck:** `{truck}`\n"
            f"🚚 **Trailer:** `{trailer}`\n"
            f"📦 **Orders:** `{orders}`\n"
            f"🚦 **Status:** {status_icon} `{status}`"
        )
        return out

    @staticmethod
    def format_stats(stats: dict[str, Any]) -> str:
        out = (
            f"📊 **Logistics Database Statistics**\n\n"
            f"• **Total Drivers:** `{stats['total_drivers']}`\n"
            f"• **Verified / Active:** `{stats['verified']}`\n"
            f"• **Blocked:** `{stats['blocked']}`\n"
            f"• **Contacted:** `{stats['contacted']}`\n"
            f"• **Average Orders:** `{stats['avg_orders']}`\n\n"
            f"🚚 **Truck / Trailer Types:**\n"
        )
        for ttype, count in stats.get("truck_types", {}).items():
            out += f"  - `{ttype}`: {count}\n"
        return out

    @staticmethod
    def format_file_info(db_file: Path, is_unlocked: bool, meta: dict[str, Any]) -> str:
        size = db_file.stat().st_size if db_file.exists() else 0
        size_str = f"{size / 1024:.2f} KB" if size >= 1024 else f"{size} bytes"

        status_str = "🔓 Unlocked (In RAM)" if is_unlocked else "🔒 Locked (Encrypted)"
        ver_str = meta.get("version", "UDB1")
        created_str = meta.get("created_at", "N/A")
        count_str = str(meta.get("record_count", "N/A")) if is_unlocked else "Encrypted"

        out = (
            f"ℹ️ **Database File Information**\n\n"
            f"• **Filename:** `{db_file.name}`\n"
            f"• **Absolute Path:** `{db_file.resolve()}`\n"
            f"• **Version:** `{ver_str}`\n"
            f"• **File Size:** `{size_str}`\n"
            f"• **Records:** `{count_str}`\n"
            f"• **Import Date:** `{created_str}`\n"
            f"• **Status:** `{status_str}`"
        )
        return out


# ============================================================================
# Main Standalone Module
# ============================================================================

class DriverSearchModule(BaseModule):
    name = "DriverSearch"
    version = "1.4"
    author = "rmx"
    description = "Logistics Intelligence Module with InlineStr/SharedStrings OpenXML Parser"

    UDB_FILENAME = "drivers.udb"
    DEFAULT_EXPORT_PASS = "uzefull2026"

    def __init__(self) -> None:
        super().__init__()
        self.db_file = Path(self.UDB_FILENAME).resolve()
        self.provider: IDriverDatabaseProvider = EncryptedFileDriverProvider(self.db_file)

    def on_load(self) -> None:
        logger.info("DriverSearch logistics module loaded.")

    def on_unload(self) -> None:
        self.provider.lock()
        logger.info("DriverSearch memory cache cleared on unload.")

    @command("ds", description="Search driver by query", usage=".ds <name | phone | truck | trailer | id>")
    async def ds_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await respond(
                event,
                "🔍 **DriverSearch Module (Beta v1.4)**\n\n"
                "• `.ds <query>` — Search driver records\n"
                "• `.imp [password]` — Import `.xlsx`, `.csv`, `.json`, or `.udb` (reply to file)\n"
                "• `.clr` — Reset module and delete `drivers.udb` file\n"
                "• `.unlock <password>` — Decrypt database in memory\n"
                "• `.lock` — Clear memory cache\n"
                "• `.fi` — View database file info & absolute path\n"
                "• `.stat` — View statistics\n"
                "• `.top` — View top drivers\n"
                "• `.rand` — View random driver record"
            )
            return

        query = " ".join(args).strip()

        try:
            results = self.provider.search(query)
            if not results:
                await respond(event, f"🔍 **No drivers found for:** `{query}`")
                return

            out = f"🔍 **Search Results ({len(results)} found):**\n\n"
            for driver in results[:5]:
                out += DriverFormatter.format_driver_card(driver) + "\n───────────────\n"

            if len(results) > 5:
                out += f"\nℹ️ *Showing 5 of {len(results)} matches.*"

            await respond(event, out)
        except PermissionError as p_err:
            await respond(event, f"🔒 `{p_err}`")
        except Exception as exc:
            await respond(event, f"❌ **Search Error:** `{exc}`")

    @command("imp", description="Import database from .xlsx, .csv, .json, or .udb", usage=".imp [password]")
    async def imp_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        reply = await self._get_reply_msg(event)
        if not reply or not reply.media or not getattr(reply.media, "document", None):
            await respond(event, "❌ **Missing reply.** Reply to an `.xlsx`, `.csv`, `.json`, or `.udb` file to import it.")
            return

        doc_name = getattr(reply.file, "name", "dataset.csv")
        password = args[0] if args else None

        await respond(event, f"⏳ **Parsing and importing `{doc_name}`...**")
        buffer = io.BytesIO()
        await reply.download_media(file=buffer)
        raw_bytes = buffer.getvalue()

        try:
            meta, records, detected_map, raw_headers = ImportPipeline.parse_file(raw_bytes, doc_name, password=password)
            count = self.provider.load_direct(meta, records)

            # Auto-export encrypted .udb file for persistence
            export_pass = password or self.DEFAULT_EXPORT_PASS
            encrypted_bytes = SecurityManager.encrypt_database(records, export_pass)
            self.db_file.write_bytes(encrypted_bytes)

            raw_h_str = "\n".join([f"• `{h}`" for h in raw_headers if h])
            map_str = "\n".join([f"• `{raw_h}` ➡️ `{target_k}` ✓" for raw_h, target_k in detected_map.items()])

            abs_path = str(self.db_file.resolve())

            await respond(
                event,
                f"✅ **Imported `{doc_name}` Successfully!**\n\n"
                f"📄 **Raw Headers Read:**\n{raw_h_str}\n\n"
                f"📋 **Detected Column Mapping:**\n{map_str}\n\n"
                f"• **Records Loaded:** `{count:,}` drivers in memory index\n"
                f"• **Encrypted Database File:** `{abs_path}`\n"
                f"• **Unlock Password:** `{export_pass}`\n\n"
                f"💡 *Search is active immediately! Use `.ds <query>` or `.rand`.*"
            )
        except Exception as exc:
            logger.exception("Import error")
            await respond(event, f"❌ **Import Failed:** `{exc}`")

    @command("clr", aliases=["reset", "clear"], description="Reset module, clear memory cache, and delete database file", usage=".clr")
    async def clr_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        self.provider.lock()
        file_deleted = False
        if self.db_file.exists():
            try:
                self.db_file.unlink()
                file_deleted = True
            except Exception as exc:
                logger.exception("Failed to delete UDB file: %s", exc)

        out = (
            f"🧹 **DriverSearch Module Reset Complete**\n\n"
            f"• **In-memory records & indexes:** Cleared\n"
            f"• **Encrypted database file:** {'Deleted' if file_deleted else 'Not present'} (`{self.db_file.name}`)\n\n"
            f"💡 *Module restored to fresh-install state. Reply to an `.xlsx`, `.csv`, `.json`, or `.udb` file with `.imp` to start.*"
        )
        await respond(event, out)

    @command("unlock", description="Decrypt database in memory", usage=".unlock <password>")
    async def unlock_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await respond(event, "Usage: `.unlock <password>`")
            return

        password = args[0]
        try:
            count = self.provider.unlock(password)
            await respond(event, f"🔓 **Database Unlocked Successfully!** ({count:,} driver records loaded into memory index)")
        except Exception as exc:
            await respond(event, f"❌ **Unlock Failed:** `{exc}`")

    @command("lock", description="Clear decrypted database from memory", usage=".lock")
    async def lock_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        self.provider.lock()
        await respond(event, "🔒 **Database locked.** Memory cache and indexes cleared.")

    @command("fi", description="Display database file information", usage=".fi")
    async def fi_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not self.db_file.exists() and not self.provider.is_unlocked():
            await respond(event, f"ℹ️ **Database File:** `{self.UDB_FILENAME}` (Not imported yet. Reply to file with `.imp`)")
            return

        meta = self.provider.get_metadata()
        out = DriverFormatter.format_file_info(self.db_file, self.provider.is_unlocked(), meta)
        await respond(event, out)

    @command("stat", description="Display database statistics", usage=".stat")
    async def stat_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        try:
            stats = self.provider.get_stats()
            await respond(event, DriverFormatter.format_stats(stats))
        except PermissionError as p_err:
            await respond(event, f"🔒 `{p_err}`")

    @command("top", description="Show top drivers by completed order count", usage=".top")
    async def top_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        try:
            top_drivers = self.provider.get_top(limit=5)
            if not top_drivers:
                await respond(event, "ℹ️ No driver records available.")
                return

            out = "🏆 **Top Logistics Drivers (Highest Orders):**\n\n"
            for idx, driver in enumerate(top_drivers, 1):
                out += f"**#{idx}** `{driver.get('name')}` — 📦 `{driver.get('order_count', 0)}` orders\n"
                out += f"   🚛 `{driver.get('truck_number')}` ({driver.get('truck_model')})\n\n"

            await respond(event, out)
        except PermissionError as p_err:
            await respond(event, f"🔒 `{p_err}`")

    @command("rand", description="Display a random driver record", usage=".rand")
    async def rand_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        try:
            driver = self.provider.get_random()
            if not driver:
                await respond(event, "ℹ️ No driver records available.")
                return
            await respond(event, f"🎲 **Random Driver Record:**\n\n{DriverFormatter.format_driver_card(driver)}")
        except PermissionError as p_err:
            await respond(event, f"🔒 `{p_err}`")

    @staticmethod
    async def _get_reply_msg(event: events.NewMessage.Event) -> Any:
        if getattr(event, "is_reply", False):
            get_reply = getattr(event, "get_reply_message", None)
            if callable(get_reply):
                res = get_reply()
                return (await res) if hasattr(res, "__await__") else res
        return None


# Registration shim
DriverSearch = DriverSearchModule
