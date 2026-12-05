#!/usr/bin/env python3
"""Adapter hook cho công cụ agent khác Claude Code (ADR-0064 lát B): `xt_adapter.py codex|gemini|cursor|copilot|grok|
opencode|opencode2`. Đọc payload của host ở stdin, đổi sang schema trung lập của guard (`{tool, command|path|tool_name,
input, cwd, project_dir}`), chạy bộ luật của guard TRONG tiến trình (nạp `.claude/hooks/guard.py` của dự án từ nguồn,
như `py_run` — AUD-SEC-074), rồi trả quyết định theo giao thức của host. Payload và giao thức từng host: research 2026-11-02 §9.

Lời gọi sửa nhiều file (Codex `apply_patch`) xét từng file — một file bị chặn là chặn cả lời gọi. Không có guard (dự án
chưa cài harness) → cho qua. Lỗi giữa chừng → `_failure_decision` của guard (fail-open về luồng, merge thì chặn —
ADR-0002, AUD-SEC-032).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import types
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

Core = Dict[str, Any]

# Tên tool của host → chế độ của guard. Khoá chữ thường; không có ở đây và không phải MCP → không xét (cho qua).
SHELL_TOOLS = {"bash", "shell", "run_shell_command", "run_terminal_command", "exec_command", "powershell"}
EDIT_TOOLS = {
    *("edit", "write", "multiedit", "write_file", "replace", "create", "search_replace", "str_replace_editor"),
    *("delete", "notebookedit"),
}
PATCH_TOOLS = {"apply_patch"}  # Codex, OpenCode: đường file nằm trong thân patch
# Tool patch riêng của host: OpenCode 2.x tên `patch`, khoá `patchText` (mã nguồn tag v2.4.3, research 2026-12-02).
HOST_PATCH_TOOLS = {"opencode2": frozenset({"patch"})}
# Tiêu đề patch: OpenCode 2.x `trim()` của JS (packages/util/src/patch.ts, tag v2.4.3; đo bằng node 2026-12-02, có
# BOM U+FEFF), Codex `trim()` của Rust (White_Space, có NEL U+0085). Adapter đọc theo dòng, cắt bằng HỢP hai tập đó và
# tập `\s` của Python mà bản regex cũ cắt (thêm U+001C–U+001F) — không yếu hơn host nào, không yếu hơn bản cũ (review
# sau merge #1009, #1010); regex lười cũ còn chạy bậc hai với dòng dài.
PATCH_TRIM = "\t\n\v\f\r\x1c\x1d\x1e\x1f \x85\xa0\u1680" + "".join(map(chr, range(0x2000, 0x200B)))
PATCH_TRIM += "\u2028\u2029\u202f\u205f\u3000\ufeff"
PATCH_HEADERS = ("*** Add File:", "*** Update File:", "*** Delete File:", "*** Move to:")
# Khoá đối số: bản đầu theo research §9; khoá thay thế (`cmd`, `file`, `filename`, `paths`, `patch`) là dạng các host
# từng dùng mà khoá thật chưa xác minh — đọc được thì xét, không trích được lệnh/đường nào → deny UNPARSED, không cho
# qua im lặng (AUD-SEC-351).
SHELL_KEYS = ("command", "cmd")
PATH_KEYS = ("file_path", "filePath", "path", "target_file", "file", "filename", "notebook_path")
PATH_LIST_KEYS = ("paths", "files", "file_paths")
PATCH_KEYS = ("command", "patchText", "input", "patch")
UNPARSED = "UNPARSED"
HOSTS = ("codex", "gemini", "cursor", "copilot", "grok", "opencode", "opencode2")


def project_root(cwd: str) -> str:
    """Gốc repo git chứa `cwd` (host chạy hook ở thư mục làm việc của phiên); không phải repo → `cwd`."""
    try:
        r = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return cwd
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else cwd


def load_guard(root: str) -> Optional[types.ModuleType]:
    """`<root>/.claude/hooks/guard.py` biên dịch từ nguồn mỗi lần (không pyc — AUD-SEC-074); không có → None."""
    p = Path(root) / ".claude" / "hooks" / "guard.py"
    if not p.is_file():
        return None
    m = types.ModuleType("guard")
    m.__file__ = str(p)
    sys.modules["guard"] = m
    exec(compile(p.read_bytes(), str(p), "exec", dont_inherit=True), m.__dict__)
    return m


def mcp_name(host: str, name: str) -> Optional[str]:
    """Tên MCP của host → `mcp__<server>__<tool>` mà luật MCP của guard đọc; không phải MCP → None. Gemini
    `mcp_<server>_<tool>` và OpenCode `<server>_<tool>` (docs OpenCode mcp-servers, đọc 2026-11-02) tách ở `_` đầu
    (server có `_` thì tách sai — giới hạn đã biết; shell/ghi/patch đã xét trước nên tool dựng sẵn không tới đây); Cursor
    `MCP:<tool>` không nêu server; Grok `server__tool` không tiền tố."""
    if name.startswith("mcp__"):
        return name
    if name.startswith("MCP:"):
        return f"mcp__{host}__{name[4:]}"
    if host == "gemini" and name.startswith("mcp_") and "_" in name[4:]:
        server, _, tool = name[4:].partition("_")
        return f"mcp__{server}__{tool}"
    # review #411 🔴: merge qua MCP từng không được xét
    if host in ("opencode", "opencode2") and "_" in name.strip("_"):
        server, _, tool = name.strip("_").partition("_")
        return f"mcp__{server}__{tool}"
    if host in ("grok", "copilot") and "__" in name.strip("_"):
        return f"mcp__{name}"
    return None


def _strings(args: Dict[str, Any], keys: Tuple[str, ...]) -> List[str]:
    return [v for k in keys for v in [args.get(k)] if isinstance(v, str) and v]


def _paths(args: Dict[str, Any]) -> List[str]:
    lists = [args.get(k) for k in PATH_LIST_KEYS]
    return _strings(args, PATH_KEYS) + [p for v in lists if isinstance(v, list) for p in v if isinstance(p, str) and p]


def patch_paths(text: str) -> List[str]:
    """Đường file trong thân patch: mỗi dòng (tách ở `\\n`) cắt `PATCH_TRIM` hai đầu, mang tiền tố của `PATCH_HEADERS` thì
    phần sau cắt `PATCH_TRIM` là đường (khoảng trắng bên trong giữ nguyên; rỗng thì bỏ). Chặt hơn parser OpenCode: dòng
    ngữ cảnh ` *** Update File: x` trong hunk cũng bị coi là tiêu đề — chặn nhầm theo hướng an toàn (nợ đã biết)."""
    found: List[str] = []
    for line in text.split("\n"):
        head = line.strip(PATCH_TRIM)
        for prefix in PATCH_HEADERS:
            path = head[len(prefix) :].strip(PATCH_TRIM) if head.startswith(prefix) else ""
            if path:
                found.append(path)
    return found


def _unparsed(tool: str, what: str) -> Core:
    why = f"adapter: tool {tool!r} không có {what} đọc được (khoá đối số lạ) — guard không xét được nên chặn (AUD-SEC-351)"
    return {"tool": UNPARSED, "reason": why}


def to_core(host: str, tool: str, args: Any, cwd: str, root: str) -> List[Core]:
    """Một lời gọi tool của host → các payload trung lập cần xét (rỗng = không có gì để chặn). Tool shell/ghi/patch mà
    không trích được lệnh/đường → một payload `UNPARSED` (`decide` chặn)."""
    args = args if isinstance(args, dict) else {}
    base: Core = {"cwd": cwd, "project_dir": root}
    low = tool.lower()
    if low in SHELL_TOOLS:
        cmds = _strings(args, SHELL_KEYS)
        return [{**base, "tool": "bash", "command": cmds[0]}] if cmds else [_unparsed(tool, "lệnh (`command`)")]
    if low in PATCH_TOOLS | HOST_PATCH_TOOLS.get(host, frozenset()):
        found = [p for t in _strings(args, PATCH_KEYS) for p in patch_paths(t)]
        return [{**base, "tool": "edit", "path": os.path.join(cwd, p)} for p in found] or [
            _unparsed(tool, "đường file")
        ]
    if low in EDIT_TOOLS:
        cores = [{**base, "tool": "edit", "path": p, "input": args} for p in _paths(args)]
        return cores or [_unparsed(tool, "đường file")]
    name = mcp_name(host, tool)
    return [{**base, "tool": "mcp", "tool_name": name, "input": args}] if name else []


def parse(host: str, raw: Any) -> Tuple[str, Any, str, str]:
    """(tool, args, cwd, phiên) từ payload của host. Copilot camelCase (`toolName`/`toolArgs`), Grok (`toolName`/
    `toolInput`), OpenCode 1.x/2.x (`tool`/`args` do plugin dựng, cùng dạng); còn lại kiểu Claude (`tool_name`/
    `tool_input`)."""
    raw = raw if isinstance(raw, dict) else {}
    tool = raw.get("tool_name") or raw.get("toolName") or raw.get("tool") or ""
    args = raw.get("tool_input", raw.get("toolInput", raw.get("toolArgs", raw.get("args"))))
    if isinstance(args, str):  # Copilot/Cursor có lúc gửi chuỗi JSON
        try:
            args = json.loads(args)
        except ValueError:
            args = {"command": args}
    cwd = raw.get("cwd") or raw.get("workspaceRoot") or (raw.get("workspace_roots") or [""])[0] or os.getcwd()
    session = raw.get("session_id") or raw.get("sessionId") or raw.get("conversation_id") or raw.get("sessionID") or ""
    return str(tool), args, str(cwd), str(session)


def decide(guard: types.ModuleType, cores: List[Core]) -> Tuple[bool, str, str]:
    """(chặn?, mã, lý do) — chặn ngay ở payload đầu tiên bị deny."""
    for core in cores:
        if core["tool"] == UNPARSED:
            return True, UNPARSED, str(core["reason"])
        try:
            out = guard.apply_policy(guard._core_decision(core))
        except Exception:  # bộ luật lỗi giữa chừng: như guard.main — fail-open trừ merge
            mode = "bash" if core["tool"] == "bash" else core["tool"]
            payload = {"tool_name": core.get("tool_name"), "tool_input": {"command": core.get("command")}}
            out = guard.apply_policy(guard._failure_decision(mode, payload, str(core.get("command") or "")))
        if out.get("decision") == "deny":
            return True, str(out.get("code") or ""), str(out.get("reason") or "")
        if out.get("commit") and out.get("no_verify"):  # Claude Code: hook Bash tự chạy cổng; host khác chỉ có git hook
            why = "`git commit --no-verify` bỏ qua sàn git hook — host này không có cổng commit của hook Claude (ADR-0064 lát C)"
            return True, "NO_VERIFY", why
        if out.get("push_no_verify"):  # AUD-SEC-352: sàn `pre-push` (nhánh chính, force, xoá nhánh từ xa) là git hook
            why = "`git push --no-verify`/`core.hooksPath` bỏ qua git hook `pre-push` — sàn của khung ở host này (ADR-0064 lát C)"
            return True, "NO_VERIFY", why
    return False, "", ""


def render(host: str, deny: bool, reason: str) -> Tuple[str, int]:
    """(stdout, exit) theo giao thức chặn của host (research §9): JSON deny là chính; Cursor đòi JSON hợp lệ cả khi
    cho qua (JSON hỏng = chặn), Gemini cho qua nói rõ."""
    if host == "codex":
        body = {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}
        return (json.dumps({"hookSpecificOutput": body}, ensure_ascii=False) if deny else ""), 0
    if host == "cursor":
        out = (
            {"permission": "deny", "user_message": reason, "agent_message": reason} if deny else {"permission": "allow"}
        )
        return json.dumps(out, ensure_ascii=False), 0
    if host == "copilot":
        doc = {"permissionDecision": "deny", "permissionDecisionReason": reason}
        return (json.dumps(doc, ensure_ascii=False) if deny else ""), 0
    if host == "gemini":
        return json.dumps(
            {"decision": "deny", "reason": reason} if deny else {"decision": "allow"}, ensure_ascii=False
        ), 0
    # grok, opencode, opencode2
    return (json.dumps({"decision": "deny", "reason": reason}, ensure_ascii=False) if deny else ""), 0


def run(host: str, raw: Any, loader: Callable[[str], Optional[types.ModuleType]] = load_guard) -> Tuple[str, int]:
    tool, args, cwd, _ = parse(host, raw)
    root = project_root(cwd)
    try:
        guard = loader(root)
        if guard is None:  # dự án chưa cài harness của khung: không có luật để áp
            return render(host, False, "")
        deny, code, reason = decide(guard, to_core(host, tool, args, cwd, root))
    except (
        Exception
    ) as exc:  # review #411 🔴: guard hỏng/không nạp được — 4/6 host coi lỗi hook là cho qua (research §9)
        why = f"guard của khung không nạp/chạy được ({type(exc).__name__}) — khôi phục .claude/hooks/guard.py [BROKEN_GUARD]"
        return render(host, True, why)
    return render(host, deny, f"{reason} [{code}]" if deny and code else reason)


def main(argv: Optional[List[str]] = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    host = argv[0] if argv else ""
    if host not in HOSTS:
        sys.stderr.write(f"xt_adapter: host phải là một trong {', '.join(HOSTS)}\n")
        return 2
    try:
        raw = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        raw = {}
    out, code = run(host, raw)
    sys.stdout.write(out)
    return code


if __name__ == "__main__":
    sys.exit(main())
