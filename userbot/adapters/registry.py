from __future__ import annotations

import ast
from userbot.adapters.base import BaseAdapter, CompatibilityReport
from userbot.adapters.dragon import DragonAdapter
from userbot.adapters.ftg import FTGAdapter
from userbot.adapters.geektg import GeekTGAdapter
from userbot.adapters.hikka import HikkaAdapter


class NativeAdapter(BaseAdapter):
    framework_name = "Uzefull Native"

    def detect(self, code: str) -> bool:
        return "BaseModule" in code or "@command" in code or "userbot.modules" in code

    def inspect(self, code: str, filename: str = "") -> CompatibilityReport:
        commands: list[str] = []
        target_stem = filename.replace(".py", "").lower() if filename else "nativemodule"
        name = filename.replace(".py", "") if filename else "NativeModule"
        description = "Native Uzefull framework module"
        author = "Uzefull Team"

        try:
            tree = ast.parse(code)
            base_module_nodes: list[ast.ClassDef] = []

            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    is_base_module = any(
                        (isinstance(b, ast.Name) and b.id == "BaseModule") or
                        (isinstance(b, ast.Attribute) and b.attr == "BaseModule")
                        for b in node.bases
                    )
                    if is_base_module:
                        base_module_nodes.append(node)

            if not base_module_nodes:
                return CompatibilityReport(
                    framework=self.framework_name,
                    status="Incompatible",
                    name=name,
                    details="✗ BaseModule not found: No class inheriting from BaseModule in file."
                )

            # Select target module class
            selected_class: ast.ClassDef = base_module_nodes[0]
            if len(base_module_nodes) > 1:
                match = next((c for c in base_module_nodes if c.name.lower().replace("module", "") == target_stem), None)
                if match:
                    selected_class = match
                else:
                    class_names = [c.name for c in base_module_nodes]
                    return CompatibilityReport(
                        framework=self.framework_name,
                        status="Incompatible",
                        name=name,
                        details=f"✗ Ambiguous module file: Multiple BaseModule subclasses found: {class_names}."
                    )

            name = selected_class.name.replace("Module", "") or name

            # Inspect commands strictly inside module methods or decorators
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for dec in node.decorator_list:
                        if (isinstance(dec, ast.Call) and getattr(dec.func, "id", "") == "command") or getattr(dec, "id", "") == "command":
                            if dec.args and isinstance(dec.args[0], ast.Constant):
                                cmd_val = str(dec.args[0].value)
                                if cmd_val not in commands:
                                    commands.append(cmd_val)
                            elif node.name not in commands:
                                commands.append(node.name)

        except SyntaxError as syn_err:
            return CompatibilityReport(
                framework=self.framework_name,
                status="Incompatible",
                name=name,
                details=f"✗ Syntax error in file line {syn_err.lineno}: {syn_err.msg}"
            )
        except Exception as exc:
            return CompatibilityReport(
                framework=self.framework_name,
                status="Incompatible",
                name=name,
                details=f"✗ Inspection failure: {exc}"
            )

        details = f"✓ Parsed AST\n✓ Found BaseModule subclass: {selected_class.name}\n✓ Registered commands: {', '.join(commands) if commands else 'None'}"
        return CompatibilityReport(
            framework=self.framework_name,
            status="Compatible",
            name=name,
            author=author,
            description=description,
            commands=commands,
            supported_features=["Native API", "Fast Dispatch", "Full Telethon Access"],
            details=details
        )


    def adapt(self, code: str, name: str = "") -> str:
        return code


class AdapterRegistry:
    adapters: list[BaseAdapter] = [
        NativeAdapter(),
        FTGAdapter(),
        HikkaAdapter(),
        DragonAdapter(),
        GeekTGAdapter(),
    ]


    @classmethod
    def detect_adapter(cls, code: str) -> BaseAdapter:
        for adapter in cls.adapters:
            if adapter.detect(code):
                return adapter
        return NativeAdapter()

    @classmethod
    def inspect_code(cls, code: str, filename: str = "") -> CompatibilityReport:
        adapter = cls.detect_adapter(code)
        return adapter.inspect(code, filename=filename)

    @classmethod
    def adapt_code(cls, code: str, filename: str = "") -> tuple[str, CompatibilityReport]:
        adapter = cls.detect_adapter(code)
        report = adapter.inspect(code, filename=filename)
        adapted_code = adapter.adapt(code, name=filename.replace(".py", ""))
        return adapted_code, report
