"""Đột biến AST bằng stdlib: lệnh `xt.py mutate-guard` (T-3655, AUD-TEST-051) và bộ đo mutation cho hàm thuần critical
(T-5410, SPEC-deterministic-engineering DE-I06/DE-I11).

`mutate-guard` chuyển nguyên từ `xt.py` (trần dòng), contract không đổi: exit 0 khi mọi mutant bị giết, 1 khi còn mutant
sống, 2 khi không có chỗ đột biến hoặc bộ test đỏ/treo lúc chưa đột biến; mutant treo hay bộ chạy lỗi đều tính là bị giết.
`measure` chạy SONG SONG với contract đó (không thay): mỗi mutant một tiến trình con `python3 xt_mutate.py <spec JSON>`,
kết quả tách `killed`/`survived`/`timeout`/`error` (lỗi bộ chạy: mutant hay module test không nạp được, không có test nào
chạy, tiến trình con chết với mã lạ). Điểm = killed / (killed + survived); `legacy` ghi lại cách contract cũ tính.
Kết quả và đề xuất: `docs/ops/MUTATION-POLICY-PILOT.md`. Module không import xt (nhận `core` khi đăng ký lệnh).
"""

from __future__ import annotations

import argparse
import ast
import concurrent.futures
import io
import json
import os
import subprocess
import sys
import types
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from types import ModuleType
from typing import Any, Final

Word = str | bool  # hằng được thay: chữ quyết định hoặc bool
# --- mutate-guard (T-3655, AUD-TEST-051): coverage 100 % chưa chứng minh test bắt được đổi CHÍNH SÁCH của guard ---------
MUTATE_FUNCS = ("decide", "policy_action", "apply_policy", "_strict_why")
MUTATE_TESTS = ("tests.test_guard_corpus", "tests.test_guard_strict", "tests.test_guard_audit1019")
# Chữ quyết định của guard → chữ thay: `deny/ask/allow` → `""`, `""` → `"deny"`.
GUARD_SWAPS: Final[Mapping[Word, Word]] = {"deny": "", "ask": "", "allow": "", "": "deny"}
MUTATE_FLIP: dict[type, type] = {
    ast.And: ast.Or,
    ast.Or: ast.And,
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.In: ast.NotIn,
    ast.NotIn: ast.In,
    ast.Is: ast.IsNot,
    ast.IsNot: ast.Is,
}

# --- đo mutation hàm thuần critical (T-5410): quyết định merge của `xt_merge_actor` (T-5407) -----------------------------
POLICY_FUNCS = ("check_verdict", "hold_stale", "actor_of")
# Verdict/bên merge → giá trị khác cùng miền; bool đảo. Khoá dict (`verdict`, `eligible`…) không đột biến.
POLICY_SWAPS: Final[Mapping[Word, Word]] = {
    "merge": "human",
    "wait": "human",
    "human": "merge",
    "session": "steward",
    "steward": "session",
    True: False,
    False: True,
}
OUTCOMES: Final = ("killed", "survived", "timeout", "error")
SURVIVED, KILLED, RUNNER_ERROR = 0, 1, 3  # mã thoát của tiến trình con `main`


class MutationInputError(Exception):
    """Không đo được: không có chỗ đột biến, hoặc bộ test không xanh khi chưa đột biến."""


class GuardMutator(ast.NodeTransformer):
    """Đột biến chính sách trong các hàm `funcs` (kể cả hàm lồng): hằng chữ/bool có trong `swaps` → giá trị thay (mặc định
    chữ quyết định của guard, `GUARD_SWAPS`), bỏ `not`, đảo `and↔or`, `==↔!=`, `in↔not in`, `is↔is not`. `target` = thứ
    tự chỗ đột biến được áp (−1 = chỉ đếm); `sites` = mô tả từng chỗ theo thứ tự duyệt — lần đếm và lần áp duyệt cùng thứ
    tự nên số khớp nhau."""

    def __init__(self, funcs: Sequence[str], target: int = -1, swaps: Mapping[Word, Word] = GUARD_SWAPS) -> None:
        self.funcs, self.target, self.depth, self.swaps = set(funcs), target, 0, swaps
        self.sites: list[str] = []

    def _site(self, node: ast.AST, desc: str, make: Callable[[], ast.AST]) -> ast.AST:
        self.sites.append(f"dòng {getattr(node, 'lineno', 0)}: {desc}")
        return ast.copy_location(make(), node) if len(self.sites) - 1 == self.target else node

    def _swap(self, value: object) -> Word | None:
        """Giá trị thay của hằng `value`; chỉ chữ và bool (`1 == True` nên số nguyên không được tra bảng)."""
        if not isinstance(value, (str, bool)) or value not in self.swaps:
            return None
        return self.swaps[value]

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        inside = int(node.name in self.funcs)
        self.depth += inside
        self.generic_visit(node)
        self.depth -= inside
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        new = self._swap(node.value) if self.depth else None
        if new is None:
            return node
        return self._site(node, f"{node.value!r} → {new!r}", lambda: ast.Constant(new))

    def visit_UnaryOp(self, node: ast.UnaryOp) -> ast.AST:
        self.generic_visit(node)
        if not self.depth or not isinstance(node.op, ast.Not):
            return node
        return self._site(node, "bỏ `not`", lambda: node.operand)

    def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
        self.generic_visit(node)
        flip = MUTATE_FLIP[type(node.op)]
        if not self.depth:
            return node
        return self._site(node, f"{type(node.op).__name__} → {flip.__name__}", lambda: ast.BoolOp(flip(), node.values))

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        self.generic_visit(node)
        flip = MUTATE_FLIP.get(type(node.ops[0]))
        if not self.depth or flip is None or len(node.ops) != 1:
            return node
        op = flip
        return self._site(
            node,
            f"{type(node.ops[0]).__name__} → {op.__name__}",
            lambda: ast.Compare(node.left, [op()], node.comparators),
        )


def _install_mutant(path: Path, mutator: GuardMutator) -> None:
    """Nạp `path` đã đột biến làm module `<tên file>` (test `import <tên>` nhận bản này)."""
    tree = mutator.visit(ast.parse(path.read_text(encoding="utf-8"), str(path)))
    mod = types.ModuleType(path.stem)
    mod.__file__ = str(path)
    sys.modules[path.stem] = mod
    exec(compile(ast.fix_missing_locations(tree), str(path), "exec"), mod.__dict__)


def _mutant_run(guard: Path, funcs: Sequence[str], target: int, tests: Sequence[str], root: Path) -> int:
    """MỘT mutant trong tiến trình này: nạp guard đã đột biến làm module `<tên file>` (test `import guard` nhận bản này)
    rồi chạy `tests`; 0 = test vẫn xanh (mutant SỐNG), 1 = test đỏ (bị giết)."""
    import unittest  # chỉ tiến trình con của mutate-guard cần

    _install_mutant(guard, GuardMutator(funcs, target))
    sys.path[:0] = [str(root), str(guard.parent)]
    suite = unittest.defaultTestLoader.loadTestsFromNames(list(tests))
    return 0 if unittest.TextTestRunner(stream=io.StringIO(), failfast=True).run(suite).wasSuccessful() else 1


def _mutant_outcome(cmd: list[str], root: Path, timeout: float) -> str:
    try:
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return "timeout"  # tính là bị giết (test treo khi chính sách đổi — vẫn là phát hiện)
    return "survived" if r.returncode == 0 else "killed"


def cmd_mutate_guard(core: ModuleType, args: argparse.Namespace) -> int:
    """`mutate-guard`: đột biến chính sách của guard, mỗi mutant một tiến trình con chạy bộ test guard. Exit 0 khi mọi
    mutant bị giết; 1 khi còn mutant sống (test chưa khoá hành vi đó); 2 khi không có chỗ đột biến hoặc bộ test đỏ ngay
    khi chưa đột biến. Chỉ stdlib (thay mutmut — spike 2026-10-26 không chấm được, `docs/archive/ops/MUTATION-2026-10-26.md`)."""
    base = core.project_dir()
    guard = Path(args.guard) if args.guard else base / ".claude" / "hooks" / "guard.py"
    funcs, tests = [f for f in args.functions.split(",") if f], [t for t in args.tests.split(",") if t]
    if args.run_one is not None:
        return _mutant_run(guard.resolve(), funcs, args.run_one, tests, base)
    counter = GuardMutator(funcs)
    counter.visit(ast.parse(guard.read_text(encoding="utf-8"), str(guard)))
    sites = counter.sites
    if not sites:
        print(f"mutate-guard: không có chỗ đột biến trong {', '.join(funcs)} của {guard}", file=sys.stderr)
        return 2
    if args.list:
        print("\n".join(f"{i:3}  {s}" for i, s in enumerate(sites)))
        return 0
    head = [sys.executable, core.self_entry(), "mutate-guard", "--guard", str(guard.resolve())]
    head += ["--functions", ",".join(funcs), "--tests", ",".join(tests), "--run-one"]
    if _mutant_outcome([*head, "-1"], base, args.timeout) != "survived":
        print("mutate-guard: bộ test đỏ hoặc treo khi CHƯA đột biến — sửa test trước", file=sys.stderr)
        return 2
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs or os.cpu_count() or 2)) as pool:
        outcomes = list(pool.map(lambda i: _mutant_outcome([*head, str(i)], base, args.timeout), range(len(sites))))
    alive = [s for s, o in zip(sites, outcomes) if o == "survived"]
    if args.json:
        print(json.dumps({"guard": str(guard), "mutants": len(sites), "survived": alive, "outcomes": outcomes}))
    else:
        print(f"mutate-guard: {len(sites)} mutant · giết {len(sites) - len(alive)} · sống {len(alive)}")
        print("\n".join(f"  ✗ sống — {s}" for s in alive))
    return 1 if alive else 0


def add_parsers(sub: Any, core: ModuleType) -> None:
    pmg = sub.add_parser(
        "mutate-guard", help="đột biến chính sách guard, chạy bộ test guard mỗi mutant — exit 1 khi còn mutant sống"
    )
    pmg.add_argument("--guard", help="file guard (mặc định .claude/hooks/guard.py của dự án)")
    pmg.add_argument("--functions", default=",".join(MUTATE_FUNCS), help="hàm được đột biến, cách nhau dấu phẩy")
    pmg.add_argument("--tests", default=",".join(MUTATE_TESTS), help="tên test unittest, cách nhau dấu phẩy")
    pmg.add_argument("--jobs", type=int, help="số mutant song song (mặc định: theo số nhân)")
    pmg.add_argument("--timeout", type=float, default=300, help="giây tối đa mỗi mutant (quá = bị giết)")
    pmg.add_argument("--list", action="store_true", help="chỉ liệt kê chỗ đột biến")
    pmg.add_argument("--json", action="store_true", help="in JSON {guard, mutants, survived, outcomes}")
    pmg.add_argument("--run-one", type=int, help=argparse.SUPPRESS)  # tiến trình con: một mutant (−1 = gốc)
    pmg.set_defaults(fn=lambda a: cmd_mutate_guard(core, a))


# --- đo song song (T-5410) ------------------------------------------------------------------------------------------------


def run_one(target: Path, funcs: Sequence[str], index: int, tests: Sequence[str], root: Path) -> int:
    """MỘT mutant (−1 = gốc) của bộ đo trong tiến trình này: `SURVIVED` khi test xanh, `KILLED` khi đỏ, `RUNNER_ERROR`
    khi mutant hay module test không nạp được hoặc không test nào chạy (không kết luận được về mutant)."""
    import unittest  # chỉ tiến trình con cần

    sys.path[:0] = [str(root), str(target.parent)]
    loader = unittest.TestLoader()
    try:
        _install_mutant(target, GuardMutator(funcs, index, POLICY_SWAPS))
        suite = loader.loadTestsFromNames(list(tests))
    except Exception:  # module test văng lỗi lúc import (không phải ImportError — loader không bọc)
        return RUNNER_ERROR
    if loader.errors:
        return RUNNER_ERROR
    result = unittest.TextTestRunner(stream=io.StringIO(), failfast=True).run(suite)
    if not result.testsRun:
        return RUNNER_ERROR
    return SURVIVED if result.wasSuccessful() else KILLED


def main(argv: Sequence[str]) -> int:
    """Tiến trình con của `measure`: `argv[0]` là spec JSON {target, funcs, index, tests, root}; lỗi bất kỳ ở đây (spec
    hỏng…) là lỗi bộ chạy, không phải mutant bị giết."""
    try:
        spec: dict[str, Any] = json.loads(argv[0])
        return run_one(Path(spec["target"]), spec["funcs"], spec["index"], spec["tests"], Path(spec["root"]))
    except Exception:
        return RUNNER_ERROR


def _outcome(cmd: list[str], root: Path, timeout: float) -> str:
    try:
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return "timeout"
    return {SURVIVED: "survived", KILLED: "killed"}.get(r.returncode, "error")


def summarize(
    target: Path, funcs: Sequence[str], tests: Sequence[str], sites: Sequence[str], outcomes: Sequence[str]
) -> dict[str, Any]:
    """Báo cáo đo: số theo loại, điểm trên mutant có kết luận (None khi không có), và `legacy` = cách `mutate-guard` tính
    (mọi kết quả khác `survived` là bị giết; exit 1 khi còn mutant sống)."""
    by = {kind: [s for s, o in zip(sites, outcomes) if o == kind] for kind in OUTCOMES}
    killed, alive = len(by["killed"]), len(by["survived"])
    return {
        "target": str(target),
        "functions": list(funcs),
        "tests": list(tests),
        "mutants": len(sites),
        "killed": killed,
        "survived": by["survived"],
        "timeout": by["timeout"],
        "error": by["error"],
        "score": round(killed / (killed + alive), 4) if killed + alive else None,
        "legacy": {"killed": len(sites) - alive, "survived": alive, "exit": 1 if alive else 0},
    }


def measure(
    target: Path, funcs: Sequence[str], tests: Sequence[str], root: Path, timeout: float, jobs: int
) -> dict[str, Any]:
    """Đo mutation của `funcs` trong `target` bằng bộ test `tests` (tên unittest, nạp từ `root`); song song `jobs`
    tiến trình con, mỗi cái tối đa `timeout` giây. Văng `MutationInputError` khi không đo được."""
    counter = GuardMutator(funcs, swaps=POLICY_SWAPS)
    counter.visit(ast.parse(target.read_text(encoding="utf-8"), str(target)))
    if not counter.sites:
        raise MutationInputError(f"không có chỗ đột biến trong {', '.join(funcs)} của {target}")
    spec = {"target": str(target.resolve()), "funcs": list(funcs), "tests": list(tests), "root": str(root)}
    head = [sys.executable, str(Path(__file__).resolve())]

    def run(index: int) -> str:
        return _outcome([*head, json.dumps({**spec, "index": index})], root, timeout)

    if (baseline := run(-1)) != "survived":
        raise MutationInputError(f"bộ test không xanh khi chưa đột biến: {baseline}")
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        outcomes = list(pool.map(run, range(len(counter.sites))))
    return summarize(target, funcs, tests, counter.sites, outcomes)


def render(report: Mapping[str, Any]) -> str:
    score = "—" if report["score"] is None else f"{report['score']:.2f}"
    lines = [
        f"mutation {Path(report['target']).name} ({', '.join(report['functions'])}): {report['mutants']} mutant ·"
        f" giết {report['killed']} · sống {len(report['survived'])} · treo {len(report['timeout'])} ·"
        f" lỗi bộ chạy {len(report['error'])} · điểm {score}"
    ]
    for kind, label in (("survived", "sống"), ("timeout", "treo"), ("error", "lỗi bộ chạy")):
        lines += [f"  ✗ {label} — {s}" for s in report[kind]]
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
