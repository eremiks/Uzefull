from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class CompatibilityReport:
    framework: str
    status: str  # "Compatible", "Partially Compatible", "Incompatible"
    name: str = ""
    author: str = ""
    version: str = "1.0"
    description: str = ""
    commands: list[str] = field(default_factory=list)
    supported_features: list[str] = field(default_factory=list)
    unsupported_features: list[str] = field(default_factory=list)
    details: str = ""

    @property
    def percentage(self) -> int:
        total = len(self.supported_features) + len(self.unsupported_features)
        if total == 0:
            return 100
        return int((len(self.supported_features) / total) * 100)

    def summary(self) -> str:
        pct = self.percentage
        status_icon = "🟢" if pct >= 90 else ("🟡" if pct >= 60 else "🔴")
        out = (
            f"{status_icon} **Module Compatibility Report**\n\n"
            f"• **Module:** `{self.name}`\n"
            f"• **Framework:** `{self.framework}`\n"
            f"• **Compatibility Score:** **{pct}%** ({self.status})\n"
        )
        if self.description:
            out += f"• **Description:** {self.description}\n"
        if self.commands:
            out += f"• **Commands:** " + ", ".join(f"`{c}`" for c in self.commands) + "\n"

        if self.supported_features:
            out += "\n**Patched / Supported Features:**\n"
            out += "\n".join(f"✓ {feat}" for feat in self.supported_features) + "\n"

        if self.unsupported_features:
            out += "\n**Unsupported Features:**\n"
            out += "\n".join(f"⚠ {feat}" for feat in self.unsupported_features) + "\n"

        return out


class BaseAdapter(ABC):
    framework_name: str = "Base"

    @abstractmethod
    def detect(self, code: str) -> bool:
        pass

    @abstractmethod
    def inspect(self, code: str, filename: str = "") -> CompatibilityReport:
        pass

    @abstractmethod
    def adapt(self, code: str, name: str = "") -> str:
        pass
