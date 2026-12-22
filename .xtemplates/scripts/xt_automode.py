"""Cảnh báo cấu hình Auto đặt nhầm ở settings dự án (D-723, T-5266).

Cấu hình của bộ phân loại (`autoMode`) chỉ được đọc từ settings người dùng, managed hoặc `--settings`; `defaultMode:
auto` ở settings dự án không có hiệu lực và còn che mặc định của người dùng. Cả hai ở `.claude/` của repo đều vô hiệu và
dễ gây hiểu nhầm — `doctor` chỉ cảnh báo, không sửa, không ghi gì ra ngoài repo.
"""

from __future__ import annotations

import os
from pathlib import Path
from types import ModuleType
from typing import Any

FILES = (".claude/settings.json", ".claude/settings.local.json")
GUIDE = "templates/RUNBOOK-AUTO-MODE.md"  # tính từ `framework/` (AUD-HAR-735)
CODE = "auto-mode"


def guide_link(runtime: ModuleType, base: Path) -> str:
    """Đường tới hướng dẫn tính từ gốc repo: repo khung có `framework/` ở gốc; dự án đích theo `XT_FRAMEWORK_LINK`
    (mặc định `.xtemplates/framework`) như blueprint (AUD-HAR-735)."""
    framework_repo = "XT_FRAMEWORK_LINK" not in os.environ and (base / "framework" / GUIDE).is_file()
    return f"{'framework' if framework_repo else runtime._rel_link(base)}/{GUIDE}"


def problems(settings: dict[str, Any]) -> list[str]:
    """Tên các khoá Auto đặt nhầm trong một object settings."""
    found = ["autoMode"] if "autoMode" in settings else []
    perms = settings.get("permissions")
    if isinstance(perms, dict) and perms.get("defaultMode") == "auto":
        found.append("permissions.defaultMode: auto")
    return found


def doctor(runtime: ModuleType, base: Path) -> list[Any]:
    """`doctor`: mỗi tệp settings dự án có khoá Auto vô hiệu → một cảnh báo kèm đường tới hướng dẫn."""
    out: list[Any] = []
    for rel in FILES:
        found = problems(runtime._read_json_obj(base / rel) or {})
        if found:
            msg = (
                f"{rel} có {', '.join(found)} — Claude Code không đọc cấu hình bộ phân loại từ settings dự án (vô hiệu)"
                f"; đặt ở settings người dùng hoặc managed, xem {guide_link(runtime, base)}"
            )
            out.append(runtime.Finding(CODE, "warn", msg))
    return out
