from __future__ import annotations

import io
import os
import re
import json
import time
import random
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional, List, Dict, Set, Tuple
from telethon import events, errors
from telethon.tl.functions.contacts import GetContactsRequest
from telethon.tl.types import User

from userbot.modules.base import BaseModule
from userbot.core.dispatcher import command, respond
from userbot.core.logger import logger

__author__ = "rmx"


# ============================================================================
# Persistent Storage & Data Models
# ============================================================================

class CampaignConfig:
    """Configurable campaign parameters."""

    def __init__(self) -> None:
        self.min_delay: float = 45.0
        self.max_delay: float = 90.0
        self.batch_size: int = 15
        self.batch_pause: float = 180.0
        self.progress_interval: int = 10
        self.history_limit: int = 5000

    def to_dict(self) -> dict[str, Any]:
        return {
            "min_delay": self.min_delay,
            "max_delay": self.max_delay,
            "batch_size": self.batch_size,
            "batch_pause": self.batch_pause,
            "progress_interval": self.progress_interval,
            "history_limit": self.history_limit,
        }

    def from_dict(self, data: dict[str, Any]) -> None:
        self.min_delay = float(data.get("min_delay", 45.0))
        self.max_delay = float(data.get("max_delay", 90.0))
        self.batch_size = int(data.get("batch_size", 15))
        self.batch_pause = float(data.get("batch_pause", 180.0))
        self.progress_interval = int(data.get("progress_interval", 10))
        self.history_limit = int(data.get("history_limit", 5000))


class StorageManager:
    """Manages persistent atomic storage for templates, campaign history, and resume state."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir
        self.data_file = base_dir / "contact_sender_data.json"

    def load_data(self) -> tuple[dict[int, str], list[dict[str, Any]], CampaignConfig, dict[str, Any]]:
        templates: dict[int, str] = {}
        history: list[dict[str, Any]] = []
        config = CampaignConfig()
        resume_state: dict[str, Any] = {}

        if not self.data_file.exists():
            templates = {
                1: "Yaxshimisiz akajon?\n'Yuklar 24/7' bot orqali yangi yuklarni kuzatib boring.\nhttps://t.me/yourbot",
                2: "Assalomu alaykum.\nBo'sh turgan paytda yangi yuklarni topish uchun botimizdan foydalaning.\nhttps://t.me/yourbot",
                3: "Salom hurmatli haydovchi!\nBot ichidagi so'rovnomada qatnashib xizmatimizni yaxshilashga yordam bering.\nhttps://t.me/yourbot",
            }
            self.save_data(templates, history, config, resume_state)
            return templates, history, config, resume_state

        try:
            raw = json.loads(self.data_file.read_text(encoding="utf-8"))
            raw_tmps = raw.get("templates", {})
            templates = {int(k): str(v) for k, v in raw_tmps.items()}
            history = raw.get("history", [])
            resume_state = raw.get("resume_state", {})
            if cfg_dict := raw.get("config"):
                config.from_dict(cfg_dict)
        except Exception as exc:
            logger.exception("Error loading ContactSender data: %s", exc)

        return templates, history, config, resume_state

    def save_data(
        self,
        templates: dict[int, str],
        history: list[dict[str, Any]],
        config: CampaignConfig,
        resume_state: dict[str, Any],
    ) -> None:
        """Atomic write using temporary file replacement."""
        try:
            data = {
                "templates": {str(k): v for k, v in templates.items()},
                "history": history[-config.history_limit:],
                "config": config.to_dict(),
                "resume_state": resume_state,
            }
            tmp_file = self.data_file.with_suffix(".json.tmp")
            tmp_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp_file.replace(self.data_file)
        except Exception as exc:
            logger.exception("Error saving ContactSender data atomically: %s", exc)


# ============================================================================
# Campaign State Engine
# ============================================================================

class CampaignState:
    """Tracks live metrics, single-session lock, and progress indicators."""

    def __init__(self) -> None:
        self.is_running: bool = False
        self.stop_requested: bool = False
        self.is_paused: bool = False
        self.campaign_id: str = "N/A"
        self.mode: str = "Idle"
        self.total_contacts: int = 0
        self.processed: int = 0
        self.sent: int = 0
        self.skipped: int = 0
        self.failed: int = 0
        self.current_contact_name: str = "N/A"
        self.current_contact_id: str = "N/A"
        self.batch_count: int = 0
        self.current_delay: float = 0.0
        self.cooldown_remaining: float = 0.0
        self.current_template_id: int = 0
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None

    def reset(self, campaign_id: str, mode: str, total: int) -> None:
        self.is_running = True
        self.stop_requested = False
        self.is_paused = False
        self.campaign_id = campaign_id
        self.mode = mode
        self.total_contacts = total
        self.processed = 0
        self.sent = 0
        self.skipped = 0
        self.failed = 0
        self.current_contact_name = "N/A"
        self.current_contact_id = "N/A"
        self.batch_count = 0
        self.current_delay = 0.0
        self.cooldown_remaining = 0.0
        self.current_template_id = 0
        self.start_time = datetime.now()
        self.end_time = None

    def restore_from_resume(self, resume_data: dict[str, Any], total: int) -> None:
        self.is_running = True
        self.stop_requested = False
        self.is_paused = False
        self.campaign_id = resume_data.get("campaign_id", "CMP-RESUMED")
        self.mode = resume_data.get("current_mode", "Resumed")
        self.total_contacts = total
        self.processed = int(resume_data.get("processed_count", 0))
        self.sent = int(resume_data.get("sent_count", 0))
        self.skipped = int(resume_data.get("skipped_count", 0))
        self.failed = int(resume_data.get("failed_count", 0))
        self.current_contact_name = "N/A"
        self.current_contact_id = str(resume_data.get("last_processed_user_id", "N/A"))
        self.batch_count = 0
        self.current_delay = float(resume_data.get("current_delay", 0.0))
        self.cooldown_remaining = 0.0
        self.current_template_id = int(resume_data.get("current_template_id", 0))

        start_str = resume_data.get("start_time")
        if start_str:
            try:
                self.start_time = datetime.strptime(start_str, "%Y-%m-%d %H:%M:%S")
            except Exception:
                self.start_time = datetime.now()
        else:
            self.start_time = datetime.now()
        self.end_time = None

    def finish(self) -> None:
        self.is_running = False
        self.end_time = datetime.now()

    @property
    def remaining(self) -> int:
        return max(0, self.total_contacts - self.processed)

    @property
    def elapsed_seconds(self) -> float:
        if not self.start_time:
            return 0.0
        end = self.end_time or datetime.now()
        return (end - self.start_time).total_seconds()

    @property
    def avg_speed_per_min(self) -> float:
        secs = self.elapsed_seconds
        if secs <= 0 or self.processed <= 0:
            return 0.0
        return round((self.processed / secs) * 60.0, 1)

    @property
    def eta_seconds(self) -> float:
        speed = self.avg_speed_per_min
        if speed <= 0 or self.remaining <= 0:
            return 0.0
        return round((self.remaining / speed) * 60.0)

    @property
    def progress_pct(self) -> float:
        if self.total_contacts <= 0:
            return 0.0
        return round((self.processed / self.total_contacts) * 100.0, 1)

    def export_persistent_dict(self, processed_user_ids: list[int]) -> dict[str, Any]:
        return {
            "running": self.is_running,
            "paused": self.is_paused or self.stop_requested,
            "campaign_id": self.campaign_id,
            "current_mode": self.mode,
            "current_contact_index": self.processed,
            "processed_count": self.processed,
            "sent_count": self.sent,
            "failed_count": self.failed,
            "skipped_count": self.skipped,
            "remaining_count": self.remaining,
            "total_contacts": self.total_contacts,
            "current_delay": self.current_delay,
            "last_processed_user_id": self.current_contact_id,
            "processed_user_ids": processed_user_ids,
            "start_time": self.start_time.strftime("%Y-%m-%d %H:%M:%S") if self.start_time else "",
            "last_update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "current_template_id": self.current_template_id,
        }


# ============================================================================
# Main ContactSender Module
# ============================================================================

class ContactSenderModule(BaseModule):
    name = "ContactSender"
    version = "2.1"
    author = "rmx"
    description = "Production-Quality Campaign Module with Atomic Persistence & Pause Lock"

    def __init__(self) -> None:
        super().__init__()
        self.storage = StorageManager(Path(".").resolve())
        self.templates: dict[int, str] = {}
        self.history: list[dict[str, Any]] = []
        self.config = CampaignConfig()
        self.resume_state: dict[str, Any] = {}
        self.state = CampaignState()
        self.last_template_id: int = 0
        self._sender_task: Optional[asyncio.Task[Any]] = None

    def on_load(self) -> None:
        self.templates, self.history, self.config, self.resume_state = self.storage.load_data()
        logger.info("ContactSender loaded (%d templates, %d history records).", len(self.templates), len(self.history))

    def on_unload(self) -> None:
        if self.state.is_running:
            self.state.stop_requested = True
        logger.info("ContactSender unloaded.")

    # ========================================================================
    # Template Management Commands
    # ========================================================================

    @command("templates", description="List all templates", usage=".templates")
    async def templates_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not self.templates:
            await respond(event, "ℹ️ No templates configured. Add one with `.addtemplate <text>` or `.setmessage`.")
            return

        out = f"📋 **Configured Message Templates ({len(self.templates)}):**\n\n"
        for tid, text in sorted(self.templates.items()):
            snippet = text.split("\n")[0][:45] + ("..." if len(text) > 45 else "")
            out += f"• **ID `#{tid}`:** `{snippet}`\n"

        out += "\n💡 *Use `.showtemplate <id>` to view full text or `.preview` to test generation.*"
        await respond(event, out)

    @command("showtemplate", description="Display full template text", usage=".showtemplate <id>")
    async def showtemplate_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args or not args[0].isdigit():
            await respond(event, "Usage: `.showtemplate <id>`")
            return

        tid = int(args[0])
        if tid not in self.templates:
            await respond(event, f"❌ Template `#{tid}` not found.")
            return

        await respond(event, f"📄 **Template #{tid}:**\n\n{self.templates[tid]}")

    @command("addtemplate", aliases=["setmessage"], description="Add reusable message template", usage=".addtemplate <text> or .setmessage")
    async def addtemplate_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        text = " ".join(args).strip()
        if not text and getattr(event, "raw_text", None):
            raw = event.raw_text
            parts = raw.split(maxsplit=1)
            if len(parts) > 1:
                text = parts[1].strip()

        if not text:
            await respond(event, "Usage: `.addtemplate <text>` or `.setmessage <multiline_text>`")
            return

        next_id = max(self.templates.keys(), default=0) + 1
        self.templates[next_id] = text
        self.storage.save_data(self.templates, self.history, self.config, self.resume_state)

        await respond(event, f"✅ **Template #{next_id} Saved!**\n\n`{text}`")

    @command("edittemplate", description="Edit an existing template", usage=".edittemplate <id> <new_text>")
    async def edittemplate_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        raw_text = getattr(event, "raw_text", "") or ""
        parts = raw_text.split(maxsplit=2)
        if len(parts) < 3 or not parts[1].isdigit():
            await respond(event, "Usage: `.edittemplate <id> <new_text>`")
            return

        tid = int(parts[1])
        new_text = parts[2].strip()

        if tid not in self.templates:
            await respond(event, f"❌ Template `#{tid}` not found.")
            return

        self.templates[tid] = new_text
        self.storage.save_data(self.templates, self.history, self.config, self.resume_state)
        await respond(event, f"✏️ **Template #{tid} updated!**\n\n`{new_text}`")

    @command("removetemplate", aliases=["deltemplate", "remtemplate"], description="Remove template by ID", usage=".removetemplate <id>")
    async def removetemplate_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args or not args[0].isdigit():
            await respond(event, "Usage: `.removetemplate <id>`")
            return

        tid = int(args[0])
        if tid not in self.templates:
            await respond(event, f"❌ Template `#{tid}` not found.")
            return

        del self.templates[tid]
        self.storage.save_data(self.templates, self.history, self.config, self.resume_state)
        await respond(event, f"🗑️ **Template #{tid} removed.**")

    @command("cleartemplates", description="Clear all templates", usage=".cleartemplates")
    async def cleartemplates_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        self.templates.clear()
        self.storage.save_data(self.templates, self.history, self.config, self.resume_state)
        await respond(event, "🧹 **All templates cleared.**")

    # ========================================================================
    # Preview & Dry Run Engine (Zero Traffic / Zero Mutations)
    # ========================================================================

    @command("preview", description="Generate sample message previews", usage=".preview [count]")
    async def preview_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not self.templates:
            await respond(event, "❌ No templates configured to preview. Add one with `.addtemplate <text>`.")
            return

        count = 1
        if args and args[0].isdigit():
            count = max(1, min(10, int(args[0])))

        out = f"🎲 **Message Generation Preview ({count} sample{'s' if count > 1 else ''}):**\n"
        out += "ℹ️ *Preview mode does not send any Telegram traffic or modify history.*\n\n"

        temp_last_id = self.last_template_id
        for i in range(1, count + 1):
            tid, text = self._select_template_with_last(temp_last_id)
            temp_last_id = tid
            out += f"**Sample #{i} (Template #{tid}):**\n{text}\n───────────────────\n"

        await respond(event, out)

    @command("dryrun", description="Simulate campaign without sending messages", usage=".dryrun")
    async def dryrun_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not self.templates:
            await respond(event, "❌ No templates configured. Add one with `.addtemplate <text>`.")
            return

        await respond(event, "⏳ **Simulating campaign dry-run (fetching & filtering contacts)...**")

        try:
            res = await event.client(GetContactsRequest(hash=0))
            all_users = res.users if hasattr(res, "users") else []
        except Exception as exc:
            await respond(event, f"❌ Failed to fetch contacts for dry-run: `{exc}`")
            return

        delivered_ids = {r.get("telegram_id") for r in self.history if r.get("status") == "Sent"}

        total_contacts = len(all_users)
        deleted_cnt = sum(1 for u in all_users if getattr(u, "deleted", False))
        bot_cnt = sum(1 for u in all_users if getattr(u, "bot", False))
        self_cnt = sum(1 for u in all_users if getattr(u, "is_self", False))
        dup_cnt = sum(1 for u in all_users if u.id in delivered_ids)

        eligible = [
            u for u in all_users
            if isinstance(u, User)
            and not u.deleted
            and not u.bot
            and not u.is_self
            and u.id not in delivered_ids
        ]

        avg_delay = (self.config.min_delay + self.config.max_delay) / 2.0
        total_delay_sec = len(eligible) * avg_delay
        total_pauses = (len(eligible) // self.config.batch_size) * self.config.batch_pause
        est_total_sec = total_delay_sec + total_pauses

        est_time_fmt = str(timedelta(seconds=int(est_total_sec)))
        est_finish = (datetime.now() + timedelta(seconds=est_total_sec)).strftime("%Y-%m-%d %H:%M:%S")

        contacts_preview = ""
        for u in eligible[:5]:
            name = f"{u.first_name or ''} {u.last_name or ''}".strip() or "Unknown"
            phone = u.phone or "N/A"
            contacts_preview += f"  - `{name}` (`{phone}` | ID: `{u.id}`)\n"

        if not contacts_preview:
            contacts_preview = "  (No eligible contacts found)\n"

        samples_preview = ""
        temp_last_id = self.last_template_id
        for i in range(1, min(4, len(self.templates) + 1)):
            tid, text = self._select_template_with_last(temp_last_id)
            temp_last_id = tid
            snippet = text.split("\n")[0][:45]
            samples_preview += f"  - **Template #{tid}:** `{snippet}...`\n"

        out = (
            f"🧪 **Campaign Dry-Run Simulation Report**\n\n"
            f"📊 **Contact Analysis:**\n"
            f"• Total Contacts Evaluated: `{total_contacts}`\n"
            f"• Deleted Users Skipped: `{deleted_cnt}`\n"
            f"• Bots Skipped: `{bot_cnt}`\n"
            f"• Self Account Skipped: `{self_cnt}`\n"
            f"• Duplicate Deliveries Skipped: `{dup_cnt}`\n"
            f"• **Eligible Targets:** `{len(eligible)}` users\n\n"
            f"⏱️ **Time & Pause Estimations:**\n"
            f"• Random Delay Range: `{self.config.min_delay}s` – `{self.config.max_delay}s` (Avg: `{avg_delay}s`)\n"
            f"• Batch Size: `{self.config.batch_size}` msgs ➡️ `{self.config.batch_pause}s` pause\n"
            f"• Total Estimated Sending Time: `{est_time_fmt}`\n"
            f"• Estimated Completion: `{est_finish}`\n\n"
            f"👥 **First 5 Selected Contacts:**\n"
            f"{contacts_preview}\n"
            f"📄 **Sample Message Rotation:**\n"
            f"{samples_preview}\n"
            f"💡 *Dry-run produced zero Telegram traffic. Use `.sendall` or `.sendmutual` to start.*"
        )
        await respond(event, out)

    # ========================================================================
    # Campaign Execution Commands & Paused Session Protection
    # ========================================================================

    @command("sendall", description="Start campaign to all contacts", usage=".sendall [force]")
    async def sendall_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        force = bool(args and args[0].lower() in {"force", "confirm", "yes"})
        await self._start_campaign(event, mode="All Contacts", mutual_only=False, is_resume=False, force=force)

    @command("sendmutual", description="Start campaign to mutual contacts only", usage=".sendmutual [force]")
    async def sendmutual_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        force = bool(args and args[0].lower() in {"force", "confirm", "yes"})
        await self._start_campaign(event, mode="Mutual Contacts Only", mutual_only=True, is_resume=False, force=force)

    @command("resume", description="Resume paused campaign", usage=".resume")
    async def resume_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if self.state.is_running:
            await respond(event, "A sending session is already running.")
            return

        if not self.resume_state or not (self.resume_state.get("paused") or self.resume_state.get("processed_user_ids")):
            await respond(event, "ℹ️ No paused or unfinished campaign session to resume.")
            return

        mode = self.resume_state.get("current_mode", "All Contacts")
        mutual_only = "Mutual" in mode
        await self._start_campaign(event, mode=f"Resumed ({mode})", mutual_only=mutual_only, is_resume=True, force=True)

    @command("sendstop", description="Safely pause campaign session", usage=".sendstop")
    async def sendstop_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not self.state.is_running:
            await respond(event, "ℹ️ No sending session is currently active.")
            return

        self.state.stop_requested = True
        self.state.is_paused = True

        # Save immediate paused state
        processed_uids = self.resume_state.get("processed_user_ids", [])
        self.resume_state = self.state.export_persistent_dict(processed_uids)
        self.storage.save_data(self.templates, self.history, self.config, self.resume_state)

        await respond(
            event,
            f"🛑 **Stop requested (Session Paused).**\n\n"
            f"Campaign will safely finish current contact operation and pause.\n"
            f"Progress saved (`{self.state.processed}` / `{self.state.total_contacts}` contacts).\n\n"
            f"💡 *Use `.resume` to continue at any time.*"
        )

    @command("sendreset", aliases=["clearcampaign"], description="Discard paused campaign session", usage=".sendreset")
    async def sendreset_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if self.state.is_running:
            await respond(event, "⚠️ Cannot reset while a campaign is running. Use `.sendstop` first.")
            return

        self.resume_state.clear()
        self.storage.save_data(self.templates, self.history, self.config, self.resume_state)
        await respond(event, "🧹 **Paused campaign session discarded.** Ready for a new campaign.")

    @command("status", description="Show live campaign status", usage=".status")
    async def status_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        st = self.state

        if not st.is_running and self.resume_state.get("paused"):
            # Display paused session summary
            p_cnt = self.resume_state.get("processed_count", 0)
            t_cnt = self.resume_state.get("total_contacts", 0)
            cmp_id = self.resume_state.get("campaign_id", "N/A")
            out = (
                f"⏸️ **ContactSender Paused Session**\n\n"
                f"• **Campaign ID:** `{cmp_id}`\n"
                f"• **Status:** 🟡 `Paused`\n"
                f"• **Processed:** `{p_cnt}` / `{t_cnt}` contacts\n"
                f"• **Sent:** `{self.resume_state.get('sent_count', 0)}` | **Failed:** `{self.resume_state.get('failed_count', 0)}`\n\n"
                f"💡 *Use `.resume` to continue from contact #{p_cnt + 1}, or `.sendreset` to clear.*"
            )
            await respond(event, out)
            return

        status_icon = "🟢" if st.is_running else "🔴"
        status_str = "Running" if st.is_running else "Stopped"

        pct = st.progress_pct
        filled = int(pct // 10)
        bar = "█" * filled + "░" * (10 - filled)

        elapsed_fmt = str(timedelta(seconds=int(st.elapsed_seconds)))
        eta_fmt = str(timedelta(seconds=int(st.eta_seconds)))
        batch_rem = max(0, self.config.batch_size - st.batch_count)

        out = (
            f"📊 **ContactSender Live Campaign Status**\n\n"
            f"• **Campaign ID:** `{st.campaign_id}`\n"
            f"• **State:** {status_icon} `{status_str}`\n"
            f"• **Mode:** `{st.mode}`\n"
            f"• **Progress:** `[{bar}] {pct}%`\n"
            f"• **Total Contacts:** `{st.total_contacts}`\n"
            f"• **Processed:** `{st.processed}` / `{st.total_contacts}`\n"
            f"• **Sent:** `{st.sent}` | **Skipped:** `{st.skipped}` | **Failed:** `{st.failed}` | **Remaining:** `{st.remaining}`\n\n"
            f"👤 **Current Target:** `{st.current_contact_name}` (`{st.current_contact_id}`)\n"
            f"⏱️ **Batch Progress:** `{st.batch_count}` / `{self.config.batch_size}` (Pause in `{batch_rem}` contacts)\n"
            f"⏳ **Elapsed:** `{elapsed_fmt}` | **ETA:** `{eta_fmt}`\n"
            f"⚡ **Average Speed:** `{st.avg_speed_per_min} contacts/min`\n"
            f"📄 **Current Template:** `#{st.current_template_id}`"
        )
        await respond(event, out)

    @command("sendcfg", description="Configure campaign parameters", usage=".sendcfg <key> <val>")
    async def sendcfg_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            cfg = self.config
            out = (
                f"⚙️ **ContactSender Configuration Parameters:**\n\n"
                f"• `min_delay`: `{cfg.min_delay}s` (Min delay between messages)\n"
                f"• `max_delay`: `{cfg.max_delay}s` (Max delay between messages)\n"
                f"• `batch_size`: `{cfg.batch_size}` (Messages before batch pause)\n"
                f"• `batch_pause`: `{cfg.batch_pause}s` (Batch pause duration)\n"
                f"• `progress_interval`: `{cfg.progress_interval}` (Status refresh interval)\n"
                f"• `history_limit`: `{cfg.history_limit}` (Max saved history records)\n\n"
                f"💡 *Update setting: `.sendcfg min_delay 30`*"
            )
            await respond(event, out)
            return

        if len(args) < 2:
            await respond(event, "Usage: `.sendcfg <key> <value>`")
            return

        key, val = args[0].lower(), args[1]
        try:
            if key in {"min_delay", "max_delay", "batch_pause"}:
                setattr(self.config, key, float(val))
            elif key in {"batch_size", "progress_interval", "history_limit"}:
                setattr(self.config, key, int(val))
            else:
                await respond(event, f"❌ Unknown configuration key `{key}`.")
                return

            self.storage.save_data(self.templates, self.history, self.config, self.resume_state)
            await respond(event, f"✅ Config `{key}` updated to `{val}`.")
        except Exception as exc:
            await respond(event, f"❌ Invalid value for `{key}`: {exc}")

    # ========================================================================
    # History & Export Commands (TXT / CSV)
    # ========================================================================

    @command("sent", description="View recent delivery log", usage=".sent")
    async def sent_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        sent_recs = [r for r in self.history if r.get("status") == "Sent"]
        if not sent_recs:
            await respond(event, "ℹ️ No successful delivery history recorded.")
            return

        out = f"📤 **Recently Sent Contacts (Last {min(10, len(sent_recs))}):**\n\n"
        for rec in reversed(sent_recs[-10:]):
            name = rec.get("display_name", "Unknown")
            phone = rec.get("phone", "N/A")
            tg_id = rec.get("telegram_id", "N/A")
            dt = rec.get("timestamp", "N/A")
            tmp_id = rec.get("template_id", 0)
            out += f"• `{name}` (`{phone}` | ID: `{tg_id}`) — Template `#{tmp_id}` ({dt})\n"

        await respond(event, out)

    @command("sentcount", description="Display total successful deliveries", usage=".sentcount")
    async def sentcount_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        sent_count = sum(1 for r in self.history if r.get("status") == "Sent")
        await respond(event, f"📊 **Total Successful Deliveries:** `{sent_count:,}` contacts")

    @command("exportsent", description="Export delivery history as TXT or CSV", usage=".exportsent <txt | csv>")
    async def exportsent_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not self.history:
            await respond(event, "ℹ️ No delivery history available to export.")
            return

        fmt = args[0].lower() if args else "txt"
        if fmt not in {"txt", "csv"}:
            await respond(event, "Usage: `.exportsent txt` or `.exportsent csv`")
            return

        await respond(event, f"⏳ **Generating {fmt.upper()} export report...**")
        dt_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if fmt == "csv":
            report_content = "Phone,Telegram ID,Username,Display Name,Campaign ID,Template,Date,Status,Reason\n"
            for rec in self.history:
                phone = rec.get("phone") or "N/A"
                tg_id = rec.get("telegram_id", "N/A")
                username = rec.get("username", "")
                name = rec.get("display_name", "Unknown").replace(",", " ")
                cmp_id = rec.get("campaign_id", "N/A")
                tmp_id = rec.get("template_id", 0)
                t_stamp = rec.get("timestamp", "N/A")
                status = rec.get("status", "Unknown")
                reason = rec.get("reason", "").replace(",", " ")
                report_content += f'"{phone}","{tg_id}","{username}","{name}","{cmp_id}","#{tmp_id}","{t_stamp}","{status}","{reason}"\n'

            ext = "csv"
        else:
            report_content = (
                f"============================================================\n"
                f"ContactSender Delivery History Report\n"
                f"Export Date: {dt_str}\n"
                f"Total Records: {len(self.history)}\n"
                f"============================================================\n\n"
            )
            for rec in self.history:
                phone = rec.get("phone") or "N/A"
                username = f"@{rec.get('username')}" if rec.get("username") else "N/A"
                tg_id = rec.get("telegram_id", "N/A")
                status = rec.get("status", "Unknown")
                tmp_id = rec.get("template_id", 0)
                t_stamp = rec.get("timestamp", "N/A")
                report_content += f"{phone} | {username} | ID: {tg_id} | Template: #{tmp_id} | Date: {t_stamp} | Status: {status}\n"

            ext = "txt"

        filename = f"contact_sender_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ext}"
        buffer = io.BytesIO(report_content.encode("utf-8"))
        buffer.name = filename

        await event.client.send_file(
            event.chat_id,
            file=buffer,
            caption=f"📄 **ContactSender Delivery History Export ({ext.upper()})**\nTotal Records: `{len(self.history)}`"
        )

    # ========================================================================
    # Core Campaign Engine
    # ========================================================================

    async def _start_campaign(self, event: events.NewMessage.Event, mode: str, mutual_only: bool, is_resume: bool, force: bool = False) -> None:
        if self.state.is_running:
            await respond(event, "A sending session is already running.")
            return

        # Paused session protection warning
        if not is_resume and not force and self.resume_state and (self.resume_state.get("paused") or self.resume_state.get("processed_user_ids")):
            p_cnt = len(self.resume_state.get("processed_user_ids", []))
            t_cnt = self.resume_state.get("total_contacts", 0)
            await respond(
                event,
                f"⚠️ **A paused sending session already exists.**\n\n"
                f"• **Campaign ID:** `{self.resume_state.get('campaign_id', 'N/A')}`\n"
                f"• **Processed:** `{p_cnt}` / `{t_cnt}` contacts\n\n"
                f"Use `.resume` to continue from contact #{p_cnt + 1},\n"
                f"or confirm starting a new campaign with `.sendall force` (or `.sendreset`) to discard previous progress."
            )
            return

        if not self.templates:
            await respond(event, "❌ **No templates configured.** Add at least one message template using `.addtemplate <text>`.")
            return

        await respond(event, f"⏳ **Fetching contacts from Telegram...** ({mode})")

        try:
            res = await event.client(GetContactsRequest(hash=0))
            all_users = res.users if hasattr(res, "users") else []
        except Exception as exc:
            logger.exception("Failed to fetch contacts")
            await respond(event, f"❌ **Failed to fetch contacts:** `{exc}`")
            return

        # History-based duplicate protection
        delivered_ids = {r.get("telegram_id") for r in self.history if r.get("status") == "Sent"}

        processed_uids: list[int] = []
        if is_resume and self.resume_state:
            processed_uids = list(self.resume_state.get("processed_user_ids", []))
            delivered_ids.update(processed_uids)

        eligible: list[User] = []
        for u in all_users:
            if not isinstance(u, User):
                continue
            if u.deleted or u.bot or u.is_self:
                continue
            if mutual_only and not u.mutual_contact:
                continue
            if u.id in delivered_ids:
                continue
            eligible.append(u)

        if not eligible:
            await respond(event, "ℹ️ No uncontacted eligible contacts found.")
            return

        if is_resume and self.resume_state:
            total_target_contacts = len(eligible) + len(processed_uids)
            self.state.restore_from_resume(self.resume_state, total_target_contacts)
        else:
            cmp_id = f"CMP-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            processed_uids.clear()
            self.state.reset(cmp_id, mode, len(eligible))

        # Atomic initial state save
        self.resume_state = self.state.export_persistent_dict(processed_uids)
        self.storage.save_data(self.templates, self.history, self.config, self.resume_state)

        await respond(
            event,
            f"🚀 **Starting Promotional Campaign!**\n\n"
            f"• **Campaign ID:** `{self.state.campaign_id}`\n"
            f"• **Target Mode:** `{self.state.mode}`\n"
            f"• **Target Contacts:** `{self.state.total_contacts}` users\n"
            f"• **Already Processed:** `{len(processed_uids)}` contacts\n"
            f"• **Random Delay:** `{self.config.min_delay}s` – `{self.config.max_delay}s`\n"
            f"• **Batch Pause:** `{self.config.batch_pause}s` after every `{self.config.batch_size}` contacts\n\n"
            f"💡 *Use `.status` to monitor live progress or `.sendstop` to pause.*"
        )

        self._sender_task = asyncio.create_task(self._run_campaign_loop(event, eligible, processed_uids))

    async def _run_campaign_loop(self, event: events.NewMessage.Event, contacts: list[User], processed_uids: list[int]) -> None:
        try:
            for user in contacts:
                if self.state.stop_requested:
                    logger.info("Campaign stop requested by user.")
                    break

                self.state.current_contact_name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "Unknown"
                self.state.current_contact_id = str(user.id)

                template_id, template_text = self._select_template_with_last(self.last_template_id)
                self.last_template_id = template_id
                self.state.current_template_id = template_id

                sent_ok, reason = await self._send_single_message(event, user, template_text)

                self.state.processed += 1
                if sent_ok:
                    self.state.sent += 1
                    self.state.batch_count += 1
                    status_lbl = "Sent"
                else:
                    if "Skipped" in reason:
                        self.state.skipped += 1
                        status_lbl = "Skipped"
                    else:
                        self.state.failed += 1
                        status_lbl = "Failed"

                self._record_history(user, template_id, status_lbl, reason)
                processed_uids.append(user.id)

                # PER-CONTACT ATOMIC STATE PERSISTENCE
                self.resume_state = self.state.export_persistent_dict(processed_uids)
                self.storage.save_data(self.templates, self.history, self.config, self.resume_state)

                if self.state.stop_requested or self.state.processed >= self.state.total_contacts:
                    break

                # Batch pause handling
                if self.state.batch_count >= self.config.batch_size:
                    logger.info("Batch pause (%d contacts reached). Sleeping for %ds...", self.config.batch_size, self.config.batch_pause)
                    self.state.batch_count = 0
                    await self._sleep_with_cooldown(self.config.batch_pause)
                else:
                    delay = random.uniform(self.config.min_delay, self.config.max_delay)
                    self.state.current_delay = round(delay, 1)
                    await self._sleep_with_cooldown(delay)

        except Exception as exc:
            logger.exception("Unexpected error in campaign loop: %s", exc)
        finally:
            self.state.finish()
            if not self.state.stop_requested and self.state.processed >= self.state.total_contacts:
                self.resume_state.clear()
            else:
                self.state.is_paused = True
                self.resume_state = self.state.export_persistent_dict(processed_uids)

            self.storage.save_data(self.templates, self.history, self.config, self.resume_state)
            await self._send_final_report(event)

    def _select_template_with_last(self, last_id: int) -> tuple[int, str]:
        keys = list(self.templates.keys())
        if not keys:
            return 0, ""

        if len(keys) == 1:
            tid = keys[0]
        else:
            candidates = [k for k in keys if k != last_id]
            tid = random.choice(candidates if candidates else keys)

        return tid, self.templates[tid]

    async def _send_single_message(self, event: events.NewMessage.Event, user: User, message_text: str) -> tuple[bool, str]:
        try:
            await event.client.send_message(user.id, message_text)
            return True, ""
        except errors.FloodWaitError as fwe:
            logger.warning("FloodWaitError: Sleeping for %d seconds...", fwe.seconds)
            self.state.cooldown_remaining = float(fwe.seconds)
            await asyncio.sleep(fwe.seconds)
            try:
                await event.client.send_message(user.id, message_text)
                return True, "Recovered after FloodWait"
            except Exception as retry_exc:
                return False, f"FloodWait Retry Error: {retry_exc}"
        except errors.UserIsBlockedError:
            return False, "User blocked userbot"
        except errors.PeerIdInvalidError:
            return False, "Invalid Peer ID"
        except errors.UserPrivacyRestrictedError:
            return False, "Privacy restricted"
        except Exception as exc:
            return False, str(exc)

    async def _sleep_with_cooldown(self, seconds: float) -> None:
        step = 1.0
        remaining = seconds
        while remaining > 0 and not self.state.stop_requested:
            self.state.cooldown_remaining = round(remaining, 1)
            sleep_time = min(step, remaining)
            await asyncio.sleep(sleep_time)
            remaining -= sleep_time
        self.state.cooldown_remaining = 0.0

    def _record_history(self, user: User, template_id: int, status: str, reason: str = "") -> None:
        rec = {
            "telegram_id": user.id,
            "phone": user.phone or "N/A",
            "username": user.username or "",
            "display_name": f"{user.first_name or ''} {user.last_name or ''}".strip() or "Unknown",
            "campaign_id": self.state.campaign_id,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "template_id": template_id,
            "status": status,
            "reason": reason,
        }
        self.history.append(rec)

    async def _send_final_report(self, event: events.NewMessage.Event) -> None:
        st = self.state
        status_title = "🛑 Campaign Paused" if st.stop_requested else "✅ Campaign Completed"
        elapsed_fmt = str(timedelta(seconds=int(st.elapsed_seconds)))

        out = (
            f"{status_title}\n\n"
            f"• **Campaign ID:** `{st.campaign_id}`\n"
            f"• **Target Mode:** `{st.mode}`\n"
            f"• **Total Contacts:** `{st.total_contacts}`\n"
            f"• **Processed:** `{st.processed}`\n"
            f"• **Successfully Sent:** `{st.sent}`\n"
            f"• **Skipped:** `{st.skipped}`\n"
            f"• **Failed:** `{st.failed}`\n"
            f"• **Elapsed Time:** `{elapsed_fmt}`\n"
            f"• **Average Speed:** `{st.avg_speed_per_min} contacts/min`\n\n"
            f"💡 *Use `.resume` to continue or `.exportsent` to download report.*"
        )
        await respond(event, out)


# Registration shim
ContactSender = ContactSenderModule
