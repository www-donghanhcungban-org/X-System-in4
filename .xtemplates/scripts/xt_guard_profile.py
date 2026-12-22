"""Đo chỉ đọc một tệp Python lớn (mặc định `.claude/hooks/guard.py`): chi phí compile, họ hàm theo tiền tố, cạnh gọi
giữa các họ và hằng dùng chung nhiều họ. Số đo cho việc quyết cụm tách và cụm nạp lười (ADR-0090, ADR-0091, T-3984).

Chỉ đọc: không ghi tệp, không chạy mã của tệp được đo. Cạnh gọi là xấp xỉ theo tên: tên cục bộ trùng tên định nghĩa
cấp tệp bị tính nhầm. Hằng IN HOA và bí danh cấp tệp (`ten = TEN_KHAC`) là nút của đồ thị: biểu thức khởi tạo của
chúng được theo như thân hàm (T-5072, AUD-ARCH-019). Exit 0 khi đo được, 2 khi đối số hoặc tệp đầu vào không đọc được."""

from __future__ import annotations

import argparse
import ast
import json
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable

DEFAULT_PATH = ".claude/hooks/guard.py"
DEFAULT_REPEAT = 5
DEFAULT_TOP = 15

Definition = ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef


def family(name: str) -> str:
    """Họ của một tên: bỏ gạch dưới đầu rồi lấy đến gạch dưới kế; tên chỉ gồm gạch dưới giữ nguyên."""
    stripped = name.lstrip("_")
    return stripped.partition("_")[0] or name


def top_level_definitions(tree: ast.Module) -> list[Definition]:
    return [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]


def span(node: Definition) -> int:
    return (node.end_lineno or node.lineno) - node.lineno + 1


def referenced(node: ast.AST, known: frozenset[str]) -> set[str]:
    """Tên trong `known` được đọc (Load) ở bên trong `node`."""
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in known}


def declared_constants(tree: ast.Module) -> frozenset[str]:
    """Tên IN HOA gán trực tiếp ở cấp tệp (`NAME = …` hoặc `NAME: kiểu = …`); gán bộ (`a, B = …`) không tính."""
    names: set[str] = set()
    for node in tree.body:
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            targets = list(node.targets)
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        names.update(t.id for t in targets if isinstance(t, ast.Name) and t.id.isupper())
    return frozenset(names)


def family_table(defs: list[Definition], fam_of: dict[str, str], total: int) -> list[dict[str, Any]]:
    counts: Counter[str] = Counter()
    lines: Counter[str] = Counter()
    for d in defs:
        counts[fam_of[d.name]] += 1
        lines[fam_of[d.name]] += span(d)
    rows = [
        {"family": f, "defs": counts[f], "lines": n, "share_pct": round(100 * n / max(total, 1), 1)}
        for f, n in lines.items()
    ]
    return sorted(rows, key=lambda r: (-r["lines"], r["family"]))


def cross_family_edges(defs: list[Definition], fam_of: dict[str, str]) -> list[dict[str, Any]]:
    known = frozenset(fam_of)
    edges: Counter[tuple[str, str]] = Counter()
    for d in defs:
        for name in referenced(d, known):
            if fam_of[name] != fam_of[d.name]:
                edges[(fam_of[d.name], fam_of[name])] += 1
    rows = [{"from": a, "to": b, "edges": n} for (a, b), n in edges.items()]
    return sorted(rows, key=lambda r: (-r["edges"], r["from"], r["to"]))


def shared_constants(defs: list[Definition], fam_of: dict[str, str], constants: frozenset[str]) -> list[dict[str, Any]]:
    users: dict[str, set[str]] = defaultdict(set)
    for d in defs:
        for name in referenced(d, constants):
            users[name].add(fam_of[d.name])
    rows = [{"name": c, "families": sorted(f)} for c, f in users.items() if len(f) > 1]
    return sorted(rows, key=lambda r: (-len(r["families"]), r["name"]))


def definition_lines(defs: list[Definition]) -> dict[str, int]:
    """Tổng số dòng theo tên định nghĩa (tên định nghĩa hai lần cộng cả hai)."""
    lines: Counter[str] = Counter()
    for d in defs:
        lines[d.name] += span(d)
    return dict(lines)


def initialisers(tree: ast.Module) -> dict[str, list[ast.expr]]:
    """Vế phải của hằng IN HOA cấp tệp và của bí danh `ten = TEN_KHAC` (vế phải là một tên trần); gán bộ không tính,
    khai báo kiểu không có giá trị bị bỏ. Tên gán nhiều lần giữ mọi vế phải."""
    out: dict[str, list[ast.expr]] = defaultdict(list)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            pairs = [(t, node.value) for t in node.targets]
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            pairs = [(node.target, node.value)]
        else:
            continue
        for target, value in pairs:
            if isinstance(target, ast.Name) and (target.id.isupper() or isinstance(value, ast.Name)):
                out[target.id].append(value)
    return dict(out)


_NESTED_SCOPES = (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def _own_scope_names(body: list[ast.stmt]) -> tuple[set[str], set[str]]:
    """(tên gán ở phạm vi của chính hàm, tên khai `global`/`nonlocal`); không đi vào hàm/lớp/lambda/comprehension lồng."""
    bound: set[str] = set()
    declared: set[str] = set()
    stack: list[ast.AST] = list(body)
    while stack:
        n = stack.pop()
        if isinstance(n, (ast.Global, ast.Nonlocal)):
            declared.update(n.names)
        elif isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load):
            bound.add(n.id)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(n.name)
        elif not isinstance(n, _NESTED_SCOPES):
            stack.extend(ast.iter_child_nodes(n))
    return bound, declared


def local_bindings(node: Definition, names: frozenset[str]) -> set[str]:
    """Tên trong `names` mà hàm `node` gán ở phạm vi của chính nó hoặc nhận làm tham số: ở đó tên là biến cục bộ, không
    phải bí danh cấp tệp (AUD-HAR-609). Thiên về giữ cạnh: lớp, tên khai `global`/`nonlocal`, và mọi thứ nằm trong hàm,
    lambda, comprehension lồng không bị coi là che (che nhầm làm bao đóng thiếu, giữ nhầm chỉ thừa cạnh)."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return set()
    a = node.args
    params = {x.arg for x in [*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg] if x is not None}
    bound, declared = _own_scope_names(node.body)
    return ((bound | params) - declared) & names


def dependency_edges(
    defs: list[Definition], constants: frozenset[str], inits: dict[str, list[ast.expr]] | None = None
) -> dict[str, set[str]]:
    """Mỗi định nghĩa, hằng hoặc bí danh cấp tệp đọc những tên cấp tệp nào (xấp xỉ theo tên, bỏ tự gọi). `inits` là
    biểu thức khởi tạo của hằng/bí danh: thiếu thì hằng là nút lá như trước."""
    inits = inits or {}
    known = frozenset(d.name for d in defs) | constants | inits.keys()
    edges: dict[str, set[str]] = {}
    aliases = frozenset(inits) - constants - {d.name for d in defs}  # bí danh chữ thường: dễ trùng tên cục bộ
    for d in defs:
        edges.setdefault(d.name, set()).update(referenced(d, known) - local_bindings(d, aliases) - {d.name})
    for name, values in inits.items():
        edges.setdefault(name, set()).update({r for v in values for r in referenced(v, known)} - {name})
    return edges


def resolve_seeds(specs: list[str], fam_of: dict[str, str]) -> set[str]:
    """`family:<họ>` lấy mọi định nghĩa của họ; tên thường phải là một định nghĩa cấp tệp có thật."""
    seeds: set[str] = set()
    for spec in specs:
        if spec.startswith("family:"):
            members = {n for n, f in fam_of.items() if f == spec.removeprefix("family:")}
        else:
            members = {spec} & fam_of.keys()
        if not members:
            raise ValueError(f"hạt giống không khớp định nghĩa nào: {spec!r}")
        seeds |= members
    return seeds


def transitive_closure(seeds: set[str], edges: dict[str, set[str]]) -> set[str]:
    seen = set(seeds)
    stack = list(seeds)
    while stack:
        for nxt in edges.get(stack.pop(), ()):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen


def entry_points(closed: set[str], edges: dict[str, set[str]]) -> list[dict[str, Any]]:
    """Định nghĩa NGOÀI bao đóng đọc vào bao đóng: những chỗ phải nhập từ module mới sau khi tách."""
    rows = [{"name": n, "into": sorted(o & closed)} for n, o in edges.items() if n not in closed and o & closed]
    return sorted(rows, key=lambda r: (-len(r["into"]), r["name"]))


def layer_split(
    seeds: set[str], closed: set[str], edges: dict[str, set[str]], lines: dict[str, int], top: int
) -> dict[str, Any]:
    """Tách bao đóng thành hai tầng không nhập vòng (T-3996, ADR-0093 mục 1): lõi = bao đóng của hàng kèm theo, gồm
    cả hạt giống mà hàng kèm theo gọi ngược (phải đi cùng lõi, nếu không lõi nhập từ cụm); cụm = phần còn lại, chỉ
    nhập từ lõi. Hằng chia theo cùng luật: hằng lõi đạt tới thuộc lõi, còn lại là hằng riêng của cụm."""
    core = transitive_closure((closed & lines.keys()) - seeds, edges)
    pulled = sorted(core & seeds, key=lambda n: (-lines[n], n))
    own = closed - core
    return {
        "core_defs": len(core & lines.keys()),
        "core_lines": sum(lines[n] for n in core & lines.keys()),
        "core_constants": len(core - lines.keys()),
        "pulled_back": [{"name": n, "lines": lines[n]} for n in pulled][:top],
        "pulled_total": len(pulled),
        "cluster_defs": len(own & lines.keys()),
        "cluster_lines": sum(lines[n] for n in own & lines.keys()),
        "cluster_constants": sorted(own - lines.keys()),
    }


def closure_report(path: Path, specs: list[str], top: int = DEFAULT_TOP) -> dict[str, Any]:
    tree = ast.parse(path.read_bytes(), str(path))
    defs = top_level_definitions(tree)
    constants = declared_constants(tree)
    lines = definition_lines(defs)
    seeds = resolve_seeds(specs, {d.name: family(d.name) for d in defs})
    edges = dependency_edges(defs, constants, initialisers(tree))
    closed = transitive_closure(seeds, edges)
    members = {n for n in closed if n in lines}
    baggage = sorted(members - seeds, key=lambda n: (-lines[n], n))
    entries = entry_points(closed, edges)
    return {
        "path": str(path),
        "seeds": len(seeds),
        "seed_lines": sum(lines[s] for s in seeds),
        "closure_defs": len(members),
        "closure_lines": sum(lines[n] for n in members),
        "total_def_lines": sum(lines.values()),
        "constants": sorted(closed - members),
        "baggage": [{"name": n, "lines": lines[n]} for n in baggage][:top],
        "baggage_total": len(baggage),
        "entry_points": entries[:top],
        "entry_total": len(entries),
        "split": layer_split(seeds, closed, edges, lines, top),
    }


def parse_python(path: Path) -> tuple[ast.Module | None, str]:
    """Đọc và phân tích một tệp Python thành cây AST. Không dùng được (đọc lỗi, cú pháp hỏng, ký tự NUL, quá sâu) →
    `(None, tên lớp lỗi)`; tên lớp lỗi không chứa đường dẫn. Một chỗ cho `symbols_for` và đồ thị import (T-5403)."""
    try:
        return ast.parse(path.read_bytes(), str(path)), ""
    except (OSError, SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        return None, type(exc).__name__


def symbols_for(base: Path, files: list[str]) -> dict[str, list[dict[str, Any]]]:
    """Định nghĩa cấp tệp (tên, loại, dòng đầu, số dòng) của từng tệp `.py` trong `files`, cho `xt.py context --symbols`.
    Cùng bộ phân tích với `--closure`; đọc lại mỗi lần, không cache bền. Bỏ qua tệp không phải `.py`, thư mục, tệp
    thiếu, tệp ngoài `base` (kể cả qua symlink) và tệp không phân tích được: thiếu khoá = không có dữ liệu."""
    root = base.resolve()
    out: dict[str, list[dict[str, Any]]] = {}
    for rel in files:
        path = (root / rel).resolve()
        if path.suffix != ".py" or not path.is_relative_to(root) or not path.is_file():
            continue
        tree, _ = parse_python(path)
        if tree is None:
            continue
        out[rel] = [
            {
                "name": d.name,
                "kind": "class" if isinstance(d, ast.ClassDef) else "def",
                "line": d.lineno,
                "lines": span(d),
            }
            for d in top_level_definitions(tree)
        ]
    return out


def compile_runs(source: bytes, name: str, repeat: int, clock: Callable[[], float]) -> list[float]:
    runs: list[float] = []
    for _ in range(repeat):
        start = clock()
        compile(source, name, "exec", dont_inherit=True)
        runs.append(clock() - start)
    return runs


def compile_summary(runs: list[float]) -> dict[str, Any]:
    ms = [r * 1000 for r in runs]
    return {"runs": len(ms), "median": statistics.median(ms), "min": min(ms), "max": max(ms)}


def profile(path: Path, repeat: int, clock: Callable[[], float], top: int = DEFAULT_TOP) -> dict[str, Any]:
    raw = path.read_bytes()  # byte như bộ nạp hook: BOM và coding cookie được tôn trọng
    runs = compile_runs(raw, str(path), repeat, clock)
    tree = ast.parse(raw, str(path))
    defs = top_level_definitions(tree)
    fam_of = {d.name: family(d.name) for d in defs}
    return {
        "path": str(path),
        "bytes": len(raw),
        "lines": raw.count(b"\n"),
        "defs": len(defs),
        "compile_ms": compile_summary(runs),
        "families": family_table(defs, fam_of, sum(span(d) for d in defs))[:top],
        "edges": cross_family_edges(defs, fam_of)[:top],
        "shared_constants": shared_constants(defs, fam_of, declared_constants(tree))[:top],
    }


def render(result: dict[str, Any], path: Path) -> str:
    c = result["compile_ms"]
    out = [
        f"{path.name}: {result['lines']} dòng, {result['bytes']} B, {result['defs']} định nghĩa cấp tệp",
        f"compile ({c['runs']} lần): trung vị {c['median']:.1f} ms, nhỏ nhất {c['min']:.1f} ms, lớn nhất {c['max']:.1f} ms",
        "Họ hàm (theo số dòng):",
        *(
            f"  {f['family']:<12} {f['defs']:>4} định nghĩa {f['lines']:>6} dòng {f['share_pct']:>5.1f} %"
            for f in result["families"]
        ),
        "Cạnh gọi giữa các họ (nhiều nhất):",
        *([f"  {e['from']} -> {e['to']}  {e['edges']}" for e in result["edges"]] or ["  (không có)"]),
        "Hằng dùng chung nhiều họ:",
        *([f"  {s['name']}: {', '.join(s['families'])}" for s in result["shared_constants"]] or ["  (không có)"]),
    ]
    return "\n".join(out)


def render_closure(result: dict[str, Any], path: Path) -> str:
    share = 100 * result["closure_lines"] / max(result["total_def_lines"], 1)
    out = [
        f"{path.name}: {result['seeds']} hạt giống ({result['seed_lines']} dòng) → bao đóng {result['closure_defs']} "
        f"định nghĩa ({result['closure_lines']} dòng, {share:.1f} % dòng định nghĩa)",
        "Hằng đi kèm: " + (", ".join(result["constants"]) or "(không có)"),
        f"Hàng kèm theo (ngoài hạt giống nhưng hạt giống cần), {result['baggage_total']} định nghĩa:",
        *([f"  {b['name']}  {b['lines']} dòng" for b in result["baggage"]] or ["  (không có)"]),
        f"Điểm vào từ ngoài (định nghĩa ngoài bao đóng đọc vào), {result['entry_total']} định nghĩa:",
        *([f"  {e['name']} -> {', '.join(e['into'])}" for e in result["entry_points"]] or ["  (không có)"]),
    ]
    s = result["split"]
    out += [
        f"Tách hai tầng: lõi {s['core_defs']} định nghĩa ({s['core_lines']} dòng, {s['core_constants']} hằng); "
        f"cụm {s['cluster_defs']} định nghĩa ({s['cluster_lines']} dòng, {len(s['cluster_constants'])} hằng riêng)",
        f"Hạt giống bị hàng kèm theo gọi ngược (phải sang lõi), {s['pulled_total']} định nghĩa:",
        *([f"  {p['name']}  {p['lines']} dòng" for p in s["pulled_back"]] or ["  (không có)"]),
    ]
    return "\n".join(out)


def positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"không phải số nguyên: {text!r}") from None
    if value < 1:
        raise argparse.ArgumentTypeError(f"phải ≥ 1: {value}")
    return value


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Đo chỉ đọc một tệp Python lớn (mặc định: guard của khung).")
    p.add_argument("--path", default=DEFAULT_PATH, help=f"tệp cần đo (mặc định {DEFAULT_PATH})")
    p.add_argument("--repeat", type=positive_int, default=DEFAULT_REPEAT, help="số lần đo thời gian compile")
    p.add_argument("--top", type=positive_int, default=DEFAULT_TOP, help="số hàng tối đa mỗi bảng")
    p.add_argument(
        "--closure",
        nargs="+",
        metavar="HẠT_GIỐNG",
        help="thay vì đo tổng quát, in bao đóng phụ thuộc của các hạt giống: tên định nghĩa hoặc `family:<họ>`",
    )
    p.add_argument("--json", action="store_true")
    return p


def run(args: argparse.Namespace, path: Path) -> tuple[dict[str, Any], str]:
    if args.closure:
        result = closure_report(path, args.closure, args.top)
        return result, render_closure(result, path)
    result = profile(path, args.repeat, time.perf_counter, args.top)
    return result, render(result, path)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.path)
    try:
        result, text = run(args, path)
    except (OSError, SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        print(f"không đọc được {path}: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
