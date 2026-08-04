from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field


@dataclass
class SecurityReport:
    is_safe: bool = True
    risk_score: int = 0  # 0 to 100
    warnings: list[str] = field(default_factory=list)
    blocked_reasons: list[str] = field(default_factory=list)

    def summary(self) -> str:
        if self.is_safe:
            return "✅ **Security Analysis: SAFE** (No suspicious code patterns detected)"
        
        reasons_text = "\n".join(f"• {r}" for r in self.blocked_reasons)
        warnings_text = "\n".join(f"• {w}" for w in self.warnings) if self.warnings else ""
        
        out = f"⚠️ **SECURITY RISK DETECTED** (Risk Score: {self.risk_score}/100)\n\n"
        out += f"**Critical Threat(s):**\n{reasons_text}\n"
        if warnings_text:
            out += f"\n**Warnings:**\n{warnings_text}\n"
        out += "\n⛔ **Module loading cancelled for safety.**"
        return out


class SecurityScanner:
    SUSPICIOUS_IMPORTS = {"subprocess", "pty", "ctypes", "code", "pdb"}
    DANGEROUS_CALLS = {"exec", "eval", "__import__", "compile", "globals", "locals"}
    SESSION_PATTERNS = [
        r"\.session\b",
        r"StringSession",
        r"session_name",
        r"telethon\.sessions",
        r"send_file\(.*\.session",
    ]

    @classmethod
    def scan(cls, code: str, filename: str = "") -> SecurityReport:
        report = SecurityReport()

        # 1. Regex pre-scan for raw string patterns (session theft, base64 obfuscation)
        for pattern in cls.SESSION_PATTERNS:
            if re.search(pattern, code, re.IGNORECASE):
                report.is_safe = False
                report.risk_score += 40
                report.blocked_reasons.append("Attempts session file access or exfiltration (*.session)")

        if re.search(r"b64decode|zlib\.decompress|marshal\.loads", code):
            report.risk_score += 25
            report.warnings.append("Contains obfuscated data decoders (base64/zlib/marshal)")

        # 2. AST static analysis
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                # Imports analysis
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name in cls.SUSPICIOUS_IMPORTS:
                            report.is_safe = False
                            report.risk_score += 35
                            report.blocked_reasons.append(f"Imports suspicious process library: `{alias.name}`")
                elif isinstance(node, ast.ImportFrom):
                    if node.module in cls.SUSPICIOUS_IMPORTS:
                        report.is_safe = False
                        report.risk_score += 35
                        report.blocked_reasons.append(f"Imports from suspicious library: `{node.module}`")

                # Function calls analysis
                elif isinstance(node, ast.Call):
                    func_name = ""
                    if isinstance(node.func, ast.Name):
                        func_name = node.func.id
                    elif isinstance(node.func, ast.Attribute):
                        func_name = node.func.attr

                    if func_name in cls.DANGEROUS_CALLS:
                        report.is_safe = False
                        report.risk_score += 45
                        report.blocked_reasons.append(f"Executes arbitrary code function: `{func_name}()`")

                    if func_name in {"system", "popen", "spawnv", "execv"} and getattr(node.func, "value", None) and getattr(node.func.value, "id", "") == "os":
                        report.is_safe = False
                        report.risk_score += 50
                        report.blocked_reasons.append(f"Executes operating system shell command: `os.{func_name}()`")

                    if func_name in {"rmtree", "unlink", "remove"} and getattr(node.func, "value", None) and getattr(node.func.value, "id", "") in {"os", "shutil"}:
                        report.risk_score += 20
                        report.warnings.append(f"Performs filesystem deletion: `{getattr(node.func.value, 'id', '')}.{func_name}()`")

        except Exception as exc:
            report.warnings.append(f"Static AST analysis error: {exc}")

        if report.risk_score >= 40:
            report.is_safe = False

        return report
