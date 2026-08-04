from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from userbot.core.config import settings

LANG_DIR = Path(__file__).resolve().parents[1] / "lang"
_translations: dict[str, dict[str, str]] = {}


def load_translations() -> None:
    _translations.clear()
    if not LANG_DIR.exists():
        return
    for lang_file in LANG_DIR.glob("*.json"):
        try:
            data = json.loads(lang_file.read_text(encoding="utf-8"))
            _translations[lang_file.stem.lower()] = data
        except Exception:
            pass


load_translations()


def get_text(key: str, locale: str | None = None, **kwargs: Any) -> str:
    lang = (locale or settings.locale or "en").lower()
    trans = _translations.get(lang) or _translations.get("en") or {}
    template = trans.get(key, key)
    if kwargs:
        try:
            return template.format(**kwargs)
        except Exception:
            return template
    return template
