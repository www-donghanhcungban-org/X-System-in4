"""Đọc dòng công việc của repo sản phẩm từ sổ giai đoạn, Gate, nghiệm thu và biên nhận triển khai."""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import datetime
import math
import os
import re
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any, TypeGuard

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

import xt

Doc = dict[str, Any]


def elapsed(start: Any, end: Any) -> float | None:
    a, b = xt._deploy_utc(start), xt._deploy_utc(end)
    return (b - a).total_seconds() if a is not None and b is not None and b >= a else None


def stage_times(history: list[Doc], deployments: list[Doc]) -> list[Doc]:
    """Một dòng mỗi lần trình. Sổ cũ thiếu thời điểm vẫn giữ mẫu với giá trị null."""
    result: list[Doc] = []
    opened: Any = None
    for e in history:
        kind = e["event"]
        if kind in ("init", "adopt"):
            opened = e.get("at")
        elif kind == "submit":
            dev_seconds = [
                duration
                for roll in deployments
                if roll["env"] == "dev"
                and roll["result"] == "deployed"
                and roll["subject"]["head"] == e["sha"]
                and elapsed(opened, roll["started"]) is not None
                and elapsed(roll["finished"], e.get("at")) is not None
                and (duration := elapsed(opened, roll["finished"])) is not None
            ]
            result.append(
                {
                    "cycle": e["cycle"],
                    "stage": e["stage"],
                    "sha": e["sha"],
                    "submitted": e.get("at"),
                    "cycle_start_to_submit_seconds": elapsed(opened, e.get("at")),
                    "cycle_start_to_confirmed_dev_seconds": min(dev_seconds, default=None),
                    "outcome": "pending",
                    "submit_to_decision_seconds": None,
                    "decided_by": None,
                }
            )
        else:  # read_stage đã phát lại thứ tự submit → reopen/approve và kiểm SHA.
            result[-1].update(
                outcome=kind,
                submit_to_decision_seconds=elapsed(result[-1]["submitted"], e.get("at")),
                decided_by=e.get("by"),
            )
    return result


def pr_lanes(path: Path | None) -> Doc | None:
    """Đọc export REST pull requests, phân làn theo nhãn trên bản export. Không gọi GitHub."""
    if path is None:
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("--merged-prs cần mảng JSON từ API pulls của GitHub")
    groups: dict[str, list[float]] = {"parallel": [], "sequential": []}
    seen: set[int] = set()
    for pr in data:
        if not isinstance(pr, dict) or "merged_at" not in pr:
            raise ValueError("Thiếu merged_at trong export pulls")
        if pr["merged_at"] is None:
            continue
        number, labels = pr.get("number"), pr.get("labels")
        span = elapsed(pr.get("created_at"), pr["merged_at"])
        if type(number) is not int or number <= 0 or number in seen or span is None:
            raise ValueError("PR đã merge có số hoặc thời điểm không hợp lệ/trùng")
        if not isinstance(labels, list) or not all(
            isinstance(i, dict) and isinstance(i.get("name"), str) for i in labels
        ):
            raise ValueError("Thiếu nhãn đã quan sát của PR")
        seen.add(number)
        lane = "parallel" if any(i["name"] == "xt-parallel" for i in labels) else "sequential"
        groups[lane].append(span / 3600)
    return {k: {"samples": len(v), "hours": xt._quantiles(v)} for k, v in groups.items()}


def optimization(base: Path, head: str | None) -> Doc:
    cfg: Doc = {}
    blob = None
    problem = None
    try:
        if head:
            cfg, blob = xt._trial_config(base, head)
    except xt.TrialRefused as exc:
        problem = str(exc)
    decisions = [r for r in xt.trial_live(xt.trial_rows(base)) if r["event"] == "decide"]
    measured = []
    for row in decisions:
        change = xt._trial_change(row, "primary")
        if change is not None and math.isfinite(change):
            measured.append(
                {"trial": row["id"], "base_sha": row["base_sha"], "verdict": row["verdict"], "change_pct": change}
            )
    return {
        "head": head,
        "config_blob_at_head": blob,
        "config_problem": problem,
        "metric_unit": cfg.get("metric", {}).get("unit"),
        "target": cfg.get("target"),
        "recorded_trials": len(decisions),
        "recorded_kept": sum(r["verdict"] == "kept" for r in decisions),
        "primary_changes": measured,
    }


def _deployment_drift(targets: list[str], env_states: Doc, facts: Doc) -> tuple[str, str, str] | None:
    """So receipt của các đích đã có current với ứng viên release đủ định danh."""
    release = facts.get("release_snapshot")
    if (
        release is not None
        and release["head"] == facts["head"]
        and release["reported_tree"] == "PASS"
        and xt._deploy_subject_ok(release.get("reported_subject"))
    ):
        candidate = release["reported_subject"]
        for env in targets:
            serving = env_states[env]["current"]["subject"]
            if (serving["content"], serving["digest"]) != (candidate["content"], candidate["digest"]):
                return (
                    "check-deployment-drift",
                    "coordinator",
                    f"Receipt hiện hành ở {env} không khớp content/digest của ứng viên release. "
                    "Đọc deploy status và kiểm bản đang phục vụ tại đích; đối chiếu quyết định phát hành/rollback, "
                    "chuẩn bị rollout đúng quyền nếu cần. Không báo ứng viên đã phát hành hoặc tự deploy.",
                )
    return None


def _completed_step(base: Path, env_states: Doc, facts: Doc) -> tuple[str, str, str]:
    targets = [name for name in xt._deploy_env_names(base) if name in ("prod", "production")]
    if not targets:
        return (
            "cycle-completed",
            "project-owner",
            "Chu kỳ đã kết thúc. Chủ dự án có thể chọn mục tiêu mới trước khi mở chu kỳ.",
        )
    # Ưu tiên sự cố ở mọi đích trước canary mở hoặc một lần phát hành mới.
    for env in targets:
        if env_states.get(env, {}).get("unknown"):
            return (
                "check-deployment-unknown",
                "coordinator",
                f"Chưa rõ bản đang phục vụ ở {env}. Đọc xt.py deploy status --env {env} --json, "
                "đối chiếu digest/smoke tại đích và giao xử lý sự cố theo runbook cho người hoặc pipeline được cấp quyền. "
                "Không khởi động deploy mới hay báo phát hành thành công khi chưa xác nhận trạng thái.",
            )
    for env in targets:
        if (env_states.get(env, {}).get("canary") or {}).get("state") == "canary":
            return (
                "check-canary",
                "coordinator",
                f"Canary ở {env} chưa có quyết định cuối. Đọc xt.py deploy status --env {env} --json; "
                f"để người hoặc pipeline được cấp quyền chạy xt.py deploy canary --env {env} --json theo runbook. "
                "Nếu wait/hold, giữ trạng thái chờ; không triển khai chồng hoặc báo đã phát hành.",
            )
    for env in targets:
        if not env_states.get(env, {}).get("current"):
            return (
                "prepare-rollout",
                "coordinator",
                f"Sổ chưa xác nhận bản hiện hành ở {env}. Chạy xt.py release-check --json cho bản sau tối ưu, "
                f"xt.py admin-plan --json và rollout-drill --env {env}. Chuyển bằng chứng cho pipeline được ủy quyền theo runbook.",
            )
    if drift := _deployment_drift(targets, env_states, facts):
        return drift
    return (
        "check-operations",
        "coordinator",
        f"Đối chiếu bản sau tối ưu với receipt hiện hành ở {', '.join(targets)}. Theo runbook, chạy xt.py ops-check "
        "cho từng môi trường với dữ liệu thực địa và ngưỡng SLO đã thống nhất trước khi tăng tải hay mở chu kỳ mới. "
        "Không coi receipt cũ hoặc báo cáo thiếu định danh ứng viên là bằng chứng đã phát hành ứng viên hiện tại.",
    )


def _flow_action(name: str, owner: str, reason: str) -> Doc:
    return {"action": name, "owner": owner, "reason": reason, "missing": []}


def _stage3_action(facts: Doc, opt: Doc) -> Doc:
    release = facts.get("release_snapshot")
    if (
        release is not None
        and release["head"] == facts["head"]
        and release["reported_tree"] == "PASS"
        and release["reported_perf"] == "PASS"
    ):
        return _flow_action(
            "check-stage3-readiness",
            "coordinator",
            "Báo cáo release đã đối chiếu ứng viên ghi perf PASS; chưa xác minh lại phép đo hay mục tiêu. "
            "Kiểm mục tiêu, bằng chứng perf và mọi cổng giai đoạn 3. Nếu đạt, trình đúng ứng viên "
            "không cần diff tối ưu; nếu chưa đạt, đo lại hoặc chạy /optimize. Không tự duyệt.",
        )
    if not opt["config_blob_at_head"]:
        return _flow_action(
            "measure-baseline",
            "coordinator",
            "Đối chiếu mục tiêu hiệu năng và chạy xt.py release-check --json trên ứng viên hiện tại. "
            "Nếu perf PASS và đã đạt mục tiêu, tiếp tục các cổng giai đoạn 3 không cần diff tối ưu. "
            "Nếu thiếu bằng chứng hoặc chưa đạt, đo baseline; chỉ khi cần phép thử mới ghi perf/trial.json và chạy /optimize.",
        )
    return _flow_action(
        "optimize",
        "coordinator",
        "Đối chiếu mục tiêu hiệu năng và chạy xt.py release-check --json trên ứng viên hiện tại. "
        "Nếu perf PASS và đã đạt mục tiêu, tiếp tục các cổng giai đoạn 3 không cần diff tối ưu. "
        "Nếu chưa đạt, dùng xt.py perf trial status kiểm đúng commit gốc rồi chạy /optimize với PLAN; thiếu bằng chứng hoặc N/A không là PASS.",
    )


def next_action(base: Path, stage: Doc | None, facts: Doc, opt: Doc, env_states: Doc) -> Doc:
    if stage is None:
        return _flow_action(
            "stage-init",
            "coordinator",
            "Dự án mới chạy xt.py stage init. Dự án đang vận hành cần chủ dự án xác định giai đoạn để adopt.",
        )
    if stage["status"] == "completed":
        return _flow_action(*_completed_step(base, env_states, facts))
    if stage["status"] == "awaiting_approval":
        observed = facts["stage"]
        if observed["changed"] != []:
            return _flow_action(
                "check-submission",
                "coordinator",
                "Chưa xác nhận được cây hiện tại khớp bản đã nộp. Đối chiếu xt.py stage status; nếu đã đổi, mở lại và trình đúng bản.",
            )
        keys = xt._xt_keys(base)
        if keys.get(xt.STAGE_APPROVAL_KEY) == xt.STAGE_AGENT_BY and stage["stage"] <= 1 + xt._ceiling(
            "stage_approval_max", keys
        ):
            return _flow_action(
                "check-approval-policy",
                "coordinator",
                f"Bản {observed['sha']} đang chờ. Đối chiếu tiêu chí giai đoạn {stage['stage']}, rồi chạy "
                f"xt.py stage approve --sha {observed['sha']} --note <bằng chứng>. Lệnh sẽ đọc quyền ở nhánh chính và kiểm đúng ứng viên.",
            )
        return _flow_action(
            "review-submission",
            "project-owner",
            f"Đối chiếu tiêu chí với bản {observed['sha']}. Duyệt đúng SHA hoặc yêu cầu sửa. Báo cáo offline không xác minh quyền tự duyệt từ remote.",
        )
    if stage["stage"] == 3 and facts["verdict"]["verdict"] == "inactive":
        return _stage3_action(facts, opt)
    step = xt.next_step(facts)
    if step["action"] == "signoff-package":
        return _flow_action(
            "review-release",
            "project-owner",
            "Ảnh chụp nghiệm thu khớp ứng viên. Chạy lại xt.py release-check --json và đối chiếu các mục chờ người trước khi ký.",
        )
    result = {k: step[k] for k in ("action", "reason", "missing", "key", "work")}
    result["owner"] = "project-owner" if step["action"] == "wait-approval" else "coordinator"
    return result


def release_rows(doc: Any) -> dict[str, Doc]:
    """Kiểm schema, đủ các hàng nền và kết luận từ cùng một snapshot. Caller đối chiếu ứng viên riêng."""
    if (
        not isinstance(doc, dict)
        or doc.get("schema") not in xt.RELEASE_SCHEMAS
        or not isinstance(doc.get("rows"), list)
        or xt._deploy_utc(doc.get("at")) is None
    ):
        raise ValueError("--release cần báo cáo đầy đủ từ release-check --json")
    rows = doc["rows"]
    if not all(
        isinstance(r, dict)
        and isinstance(r.get("id"), str)
        and r.get("level") in ("BLOCKER", "SHOULD")
        and (r.get("result") in ("PASS", "FAIL", "N/A") or (r.get("result"), r.get("level")) == ("WARN", "SHOULD"))
        for r in rows
    ):
        raise ValueError("Hàng nghiệm thu không hợp lệ")
    by_id = {r["id"]: r for r in rows}
    if len(by_id) != len(rows) or not set(xt.RELEASE_ROWS).issubset(by_id):
        raise ValueError("Thiếu hoặc trùng hàng trong báo cáo nghiệm thu")
    fails = [r["id"] for r in rows if r.get("level") == "BLOCKER" and r["result"] == "FAIL"]
    waived = doc.get("waived", {})
    waivable = {
        key for key, _ in xt.RELEASE_RUN_KEYS if by_id[key]["result"] == "N/A" and by_id[key]["level"] == "BLOCKER"
    }
    if not isinstance(waived, dict) or not set(waived) <= waivable:
        raise ValueError("Danh sách miễn không hợp lệ")
    human = [r["id"] for r in rows if r.get("level") == "BLOCKER" and r["result"] == "N/A" and r["id"] not in waived]
    verdict = "NO-GO" if fails else "GO (chờ người)" if human else "GO"
    if (doc.get("fails"), doc.get("human"), doc.get("verdict")) != (fails, human, verdict) or doc.get("go") is not (
        not fails
    ):
        raise ValueError("Kết luận của báo cáo không khớp các hàng nghiệm thu")
    return by_id


def bound_release(base: Path, path: str | None) -> Doc | None:
    if path is None:
        return None
    return bind_release_document(base, json.loads(Path(path).read_text(encoding="utf-8")))


def bind_release_document(base: Path, doc: Any) -> Doc:
    """Đối chiếu đúng snapshot caller đã đọc với checkout và nguồn bằng chứng cục bộ."""
    by_id = release_rows(doc)
    artifact_row, artifacts = xt._release_artifacts(base)
    tree, head, readable = xt._release_tree(base)
    subject, why = xt._release_subject(
        base, artifacts, head, tree_readable=readable, tree_clean=tree["result"] == "PASS"
    )
    if (
        not readable
        or why
        or not head
        or doc.get("head") != head
        or doc.get("subject") != subject
        or doc.get("artifacts") != artifacts
    ):
        raise ValueError("Snapshot release không khớp HEAD, cây mã hoặc artifact hiện tại; chạy lại release-check")
    if doc.get("waived", {}) != xt._human_na_waivers(base, doc["rows"], subject):
        raise ValueError("Miễn N/A không khớp chữ ký §5 của người trên ứng viên")
    # Các nguồn này có thể thay đổi dù cùng commit (sổ vòng không theo git hoặc sổ giai đoạn được miễn vân tay).
    local_rows = [tree, xt._release_stage(base), xt._release_verify(base), *xt._release_deploy(base, subject)]
    if artifact_row is not None:
        local_rows.append(artifact_row)
    for now in local_rows:
        prior = by_id.get(now["id"], {})
        if (prior.get("result"), prior.get("level")) != (now["result"], now["level"]):
            raise ValueError(f"Hàng {now['id']} đã đổi sau khi ghi báo cáo; chạy lại release-check")
    return {
        **{key: doc[key] for key in ("head", "fails", "human", "verdict")},
        "reported_tree": tree["result"],
        "reported_perf": by_id["perf"]["result"],
        "reported_subject": {key: subject[key] for key in ("head", "content", "digest")},
    }


ESCAPE_WINDOW_DAYS = 14  # cửa sổ quan sát lỗi lọt sau merge (SPEC-slice-ledger §2.4)


def _valid_event(ev: Any) -> TypeGuard[Doc]:
    return (
        isinstance(ev, dict)
        and ev.get("schema") == 1
        and ev.get("kind") in xt.SLICE_KINDS
        and all(isinstance(ev.get(k), str) for k in ("slice", "ref"))
        and isinstance(ev.get("data"), dict)
        and xt._deploy_utc(ev.get("at")) is not None
    )


def _slice_event(line: str) -> Doc | None:
    try:
        ev = json.loads(line)
    except (ValueError, RecursionError):  # JSON lồng quá sâu ném RecursionError
        return None
    return ev if _valid_event(ev) else None


def read_slices(base: Path) -> tuple[list[Doc], int]:
    """(sự kiện hợp lệ của mọi sổ lát, số dòng hỏng). Dòng hỏng bị bỏ, không làm hỏng số khác."""
    events: list[Doc] = []
    invalid = 0
    folder = xt.state_dir(base) / xt.SLICES_SUBDIR
    for path in sorted(folder.glob("*.jsonl")) if folder.is_dir() else []:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, ValueError):
            invalid += 1
            continue
        for line in filter(str.strip, lines):
            ev = _slice_event(line)
            events += [ev] if ev else []
            invalid += ev is None
    return events, invalid


# Lịch sử xuất (SPEC-slice-ledger §2.7, T-5011): sổ lát là trạng thái máy theo checkout, mất khi xoá worktree hay sang
# máy khác. `--export-slices` gộp sổ của một checkout vào một tệp JSONL bền (mỗi dòng một sự kiện kèm commit nguồn);
# `--slice-history` đọc lại ở phiên khác. Một sự kiện là một dù đọc từ nhiều nguồn (định danh = băm nội dung).
HISTORY_SCHEMA = 1
COMMIT_RE = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")


def event_key(ev: Doc) -> str:
    """Định danh nội dung của sự kiện: cùng dòng ở sổ cục bộ, ở lịch sử, hay xuất hai lần là một sự kiện."""
    return hashlib.sha256(json.dumps(ev, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def _history_record(line: str) -> Doc | None:
    try:
        rec = json.loads(line)
    except (ValueError, RecursionError):
        return None
    if not isinstance(rec, dict) or rec.get("schema") != HISTORY_SCHEMA or not _valid_event(rec.get("event")):
        return None
    origin = rec.get("origin")
    commit = origin.get("commit") if isinstance(origin, dict) else None
    return rec if isinstance(commit, str) and COMMIT_RE.fullmatch(commit) else None


def read_history(paths: list[Path]) -> tuple[list[Doc], int]:
    """(bản ghi hợp lệ của các tệp lịch sử, số dòng hỏng). Tệp nêu rõ mà không đọc được → lỗi (không âm thầm thiếu số)."""
    records: list[Doc] = []
    invalid = 0
    for path in paths:
        for line in filter(str.strip, path.read_text(encoding="utf-8").splitlines()):
            rec = _history_record(line)
            records += [rec] if rec else []
            invalid += rec is None
    return records, invalid


def merged_events(base: Path, history: list[Path]) -> tuple[list[Doc], int, Doc]:
    """Sự kiện của sổ cục bộ rồi của lịch sử, mỗi sự kiện một lần; kèm số dòng hỏng và nguồn gốc của lịch sử."""
    local, invalid = read_slices(base)
    records, bad = read_history(history)
    unique: dict[str, Doc] = {}
    for ev in local + [r["event"] for r in records]:
        unique.setdefault(event_key(ev), ev)
    doc = {
        "files": len(history),
        "records": len(records),
        "duplicates": len(local) + len(records) - len(unique),
        "commits": sorted({r["origin"]["commit"] for r in records}),
    }
    return list(unique.values()), invalid + bad, doc


def _append_record(fd: int, line: bytes, size: int) -> None:
    try:
        if os.write(fd, line) != len(line):
            raise OSError("ghi thiếu byte lịch sử")
    except OSError:
        os.ftruncate(fd, size)
        raise


def export_slices(base: Path, out: Path) -> Doc:
    """Gộp sổ lát của checkout `base` vào tệp lịch sử `out` (tạo nếu chưa có, chỉ nối thêm, không theo liên kết): sự kiện
    đã có trong `out` không ghi lại; mỗi dòng mới kèm `origin.commit` = HEAD của checkout. Không đọc được HEAD → ValueError."""
    commit = xt._git_head(base)
    if not commit or not COMMIT_RE.fullmatch(commit):
        raise ValueError("không đọc được commit HEAD của dự án — bản xuất cần nguồn gốc commit")
    events, invalid = read_slices(base)
    fc = xt._fcntl()
    if fc is None:
        raise OSError("không có flock để khóa lịch sử")
    origin = {"commit": commit, "exported_at": xt.now_iso()}
    fd = os.open(out, os.O_RDWR | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    written = 0
    try:
        fc.flock(fd, fc.LOCK_EX)
        known = {event_key(r["event"]) for r in read_history([out])[0]}
        size = os.fstat(fd).st_size
        prefix = b"\n" if size and os.pread(fd, 1, size - 1) != b"\n" else b""
        for ev in events:
            if (key := event_key(ev)) not in known:
                known.add(key)
                rec = {"schema": HISTORY_SCHEMA, "event": ev, "origin": origin}
                # một lệnh write mỗi dòng trên O_APPEND: hai checkout xuất cùng lúc không xen dòng của nhau
                line = prefix + (json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
                _append_record(fd, line, size)
                prefix = b""
                written += 1
    finally:
        os.close(fd)
    return {"out": str(out), "commit": commit, "written": written, "skipped": len(events) - written, "invalid": invalid}


def _amount(value: Any) -> TypeGuard[float]:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= sys.float_info.max


PRICE_OF = {
    "in": "in",
    "out": "out",
    "cr": "cache_read",
    "cw5": "cache_write_5m",
    "cw1h": "cache_write_1h",
    "rs": "reasoning",
}
LAYER_KEYS = ("cr", "cw5", "cw1h", "rs")
CACHE_HIT_DENOMINATOR = "sum(in + cr + cw5 + cw1h) của các sự kiện có lớp cache trong cohort"


def _layer_price(price: Doc, layer: str) -> object:
    """Giá USD/MTok của lớp; `reasoning` không có giá riêng thì tính theo giá `out` (SPEC-slice-ledger §2.6)."""
    value = price.get(f"usd_per_mtok_{PRICE_OF[layer]}")
    return price.get("usd_per_mtok_out") if value is None and layer == "rs" else value


def _cost_usd_exact(data: Doc) -> Fraction | None:
    """`usd` khai thẳng, hoặc token quy đổi bằng giá có nguồn và ngày; thiếu giá của một lớp có token → None (không đoán
    giá, không mượn giá lớp khác); lớp 0 token không cần giá."""
    if _amount(data.get("usd")):
        return Fraction(str(data["usd"]))
    price, tokens = data.get("price"), data.get("tokens")
    if not (isinstance(price, dict) and isinstance(tokens, dict) and price.get("source") and price.get("as_of")):
        return None
    total = Fraction()
    for k in ("in", "out", *LAYER_KEYS):
        n = tokens.get(k)
        if k in LAYER_KEYS and n in (None, 0):
            continue  # lớp 0 token (hay vắng) không cần giá
        p = _layer_price(price, k)
        if not (_amount(n) and _amount(p)):
            return None
        total += Fraction(str(n)) * Fraction(str(p))
    return total / 1_000_000


def _usd_float(usd: Fraction) -> float:
    """Giữ biểu diễn float cũ ở ranh giới báo cáo, kể cả tổng quá miền float."""
    try:
        return float(usd)
    except OverflowError:
        return math.inf


def _cost_usd(data: Doc) -> float | None:
    usd = _cost_usd_exact(data)
    return None if usd is None else _usd_float(usd)


def cost_per_slice(events: list[Doc]) -> tuple[Doc | None, str]:
    """{lát: USD}; mỗi `cost_id` (ref) tính một lần. Không có sự kiện → `no_source`; một khoản không quy đổi → `unpriced`;
    có khoản khai `partial` (số chỉ là một phần của lượt, T-5011) → giá trị kèm `partial` (tổng thấp hơn thật). Khoản của
    gói thuê bao (`plan`) chỉ báo usage: không quy ra tiền, không vào tổng (§2.6)."""
    costs = _costs(events)
    if not costs:
        return None, "no_source"
    total: dict[str, float] = {}
    for ev in (e for e in costs.values() if not e["data"].get("plan")):
        usd = _cost_usd(ev["data"])
        if usd is None:
            return None, "unpriced"
        total[ev["slice"]] = total.get(ev["slice"], 0.0) + usd
    why = "partial" if any(ev["data"].get("partial") is True for ev in costs.values()) else ""
    return {k: round(v, 6) for k, v in sorted(total.items())}, why


def _layered(events: list[Doc]) -> list[dict[str, float]]:
    """Token của các sự kiện `cost` (mỗi `cost_id` một lần) có ít nhất một lớp cache/reasoning hợp lệ; dòng cũ chỉ có
    `in`/`out` là *thiếu* lớp, không phải 0 (§2.6)."""
    out: list[dict[str, float]] = []
    for ev in _costs(events).values():
        tokens = ev["data"].get("tokens")
        if isinstance(tokens, dict) and any(_amount(tokens.get(k)) for k in LAYER_KEYS if k in tokens):
            out.append({k: float(tokens[k]) for k in ("in", "out", *LAYER_KEYS) if _amount(tokens.get(k))})
    return out


def cache_tokens(events: list[Doc]) -> tuple[Doc | None, str]:
    """Tổng token theo lớp trên các sự kiện có lớp; chưa có sự kiện nào → `no_events`."""
    layered = _layered(events)
    if not layered:
        return None, "no_events"
    return {k: sum(t.get(k, 0.0) for t in layered) for k in ("in", "out", *LAYER_KEYS)}, ""


def cache_hit_rate(events: list[Doc]) -> tuple[float | None, str]:
    """`sum(cr)` / `sum(in + cr + cw5 + cw1h)`: cộng token rồi chia một lần, không trung bình tỉ lệ từng sự kiện; mẫu số 0
    → `no_events` (không phải 0)."""
    layered = _layered(events)
    den = sum(t.get(k, 0.0) for t in layered for k in ("in", "cr", "cw5", "cw1h"))
    if not den:
        return None, "no_events"
    return round(sum(t.get("cr", 0.0) for t in layered) / den, 6), ""


def cache_layers(events: list[Doc]) -> Doc:
    """Độ phủ lớp cache: `{events_total, events_with_layers}` (mỗi `cost_id` một lần)."""
    return {"events_total": len(_costs(events)), "events_with_layers": len(_layered(events))}


def _costs(events: list[Doc]) -> dict[str, Doc]:
    """{cost_id: sự kiện sớm nhất} — hoà thời điểm thì theo định danh nội dung: lát nhận khoản không phụ thuộc thứ tự đọc
    sổ hay thứ tự hai worktree xuất vào lịch sử (T-5011)."""
    costs: dict[str, Doc] = {}
    floor = datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)
    for ev in sorted(
        (e for e in events if e["kind"] == "cost"), key=lambda e: (xt._deploy_utc(e.get("at")) or floor, event_key(e))
    ):
        costs.setdefault(ev["ref"], ev)
    return costs


COST_OUTCOMES = ("green", "red", "refused", "cancelled")


def cost_turns(events: list[Doc]) -> Doc:
    """Lượt có cost (mỗi `cost_id` một lần) theo kết cục `loop record` ghi (T-5011); sự kiện không mang kết cục
    (`pr reviewed`, dòng trước T-5011) → `unrecorded`. `partial` = số lượt khai chi phí chưa đủ."""
    costs = [ev["data"] for ev in _costs(events).values()]
    by_outcome: dict[str, int] = {}
    for data in costs:
        key = data.get("outcome") if data.get("outcome") in COST_OUTCOMES else "unrecorded"
        by_outcome[str(key)] = by_outcome.get(str(key), 0) + 1
    return {"total": len(costs), "by_outcome": by_outcome, "partial": sum(d.get("partial") is True for d in costs)}


def cost_observations(events: list[Doc]) -> Doc:
    """Độ phủ khoản đã ghi, không suy tổng lượt hoặc gộp main/subagent khi thiếu nguồn."""
    payloads: dict[str, dict[str, Doc]] = {}
    slices: dict[str, set[str]] = {}
    for ev in events:
        if ev["kind"] != "cost":
            continue
        ref, data = ev["ref"], ev["data"]
        key = json.dumps(data, ensure_ascii=False, sort_keys=True)
        payloads.setdefault(ref, {})[key] = data
        slices.setdefault(ref, set()).add(ev["slice"])
    observed = [next(iter(rows.values())) for rows in payloads.values() if len(rows) == 1]
    scope_counts = {"main": 0, "subagent": 0, "unknown": 0}
    layer_counts = dict.fromkeys(("in", "out", *LAYER_KEYS), 0)
    for data in observed:
        scope = data.get("scope")
        scope_counts[scope if scope in ("main", "subagent") else "unknown"] += 1
        usage = data.get("tokens")
        if isinstance(usage, dict):
            for layer in layer_counts:
                if _amount(usage.get(layer)):
                    layer_counts[layer] += 1
    return {
        "schema": 1,
        "recorded_cost_ids": len(payloads),
        "conflicting_payload_ids": len(payloads) - len(observed),
        "multi_slice_ids": sum(len(group) > 1 for group in slices.values()),
        "partial_ids": sum(data.get("partial") is True for data in observed),
        "scope_counts": scope_counts,
        "layer_counts": layer_counts,
        "journey_turns_total": None,
        "parent_child_overlap_verified": False,
    }


def conflicted_rate(events: list[Doc]) -> tuple[float | None, str]:
    """Tỷ lệ PR từng thấy `mergeable: CONFLICTING` trên số PR có sự kiện `pr`."""
    prs: dict[str, bool] = {}
    for ev in events:
        if ev["kind"] == "pr":
            prs[ev["ref"]] = prs.get(ev["ref"], False) or ev["data"].get("mergeable") == "CONFLICTING"
    if not prs:
        return None, "no_events"
    return round(sum(prs.values()) / len(prs), 4), ""


def escaped(events: list[Doc], now: Any) -> tuple[Doc | None, str]:
    """Sự cố trỏ PR đã merge, trong cửa sổ 14 ngày, chỉ tính PR đã đóng cửa sổ; còn PR mở cửa sổ → kèm `window_open`."""
    merged: dict[str, Any] = {}
    for ev in events:
        if ev["kind"] == "merged":
            merged.setdefault(ev["ref"], xt._deploy_utc(ev["at"]))
    if not merged:
        return None, "no_events"
    window = datetime.timedelta(days=ESCAPE_WINDOW_DAYS)
    closed = {pr for pr, at in merged.items() if at + window <= now}
    if not closed:
        return None, "window_open"
    severity: dict[str, int] = {}
    for ev in events:
        pr, at = ev["data"].get("introduced_by"), xt._deploy_utc(ev["at"])
        if (
            ev["kind"] == "incident"
            and isinstance(pr, str)
            and pr in closed
            and merged[pr] <= at <= merged[pr] + window
        ):
            key = str(ev["data"].get("severity") or "unknown")
            severity[key] = severity.get(key, 0) + 1
    doc = {"closed_prs": len(closed), "open_prs": len(merged) - len(closed), "by_severity": severity}
    return doc, "window_open" if len(closed) < len(merged) else ""


def lead_time_hours(events: list[Doc]) -> tuple[Doc | None, str]:
    """{lát: giờ} từ `requirement` đầu tiên tới `deployed` production đầu tiên — theo đồng hồ, không cộng việc song song."""
    first: dict[tuple[str, str], Any] = {}
    for ev in events:
        kind = (
            f"deployed:{ev['ref']}"
            if ev["kind"] == "deployed" and ev["ref"] not in ("prod", "production")
            else ev["kind"]
        )
        at, key = xt._deploy_utc(ev["at"]), (ev["slice"], kind)
        first[key] = at if key not in first or at < first[key] else first[key]
    hours = {
        s: round((at - first[(s, "requirement")]).total_seconds() / 3600, 3)
        for (s, kind), at in sorted(first.items())
        if kind == "deployed" and (s, "requirement") in first
    }
    return (hours, "") if hours else (None, "no_events")


# Loại có thể vắng ở lát hoàn toàn ổn (không có sự cố, không cần review, không tín hiệu tiến triển — T-5506) — không vào
# mẫu số `ratio` (D-694).
OPTIONAL_SLICE_KINDS = ("review", "incident", "progress")
REQUIRED_SLICE_KINDS = tuple(k for k in xt.SLICE_KINDS if k not in OPTIONAL_SLICE_KINDS)


def kind_coverage(events: list[Doc]) -> Doc:
    """{lát: loại sự kiện có, loại thiếu (đủ 10 loại), tỷ lệ loại bắt buộc đã có} — SPEC-slice-ledger §2.4. Lát chưa có dòng
    hợp lệ nào không hiện (sổ không biết lát đó)."""
    seen: dict[str, set[str]] = {}
    for ev in events:
        seen.setdefault(ev["slice"], set()).add(ev["kind"])
    return {
        sid: {
            "present": [k for k in xt.SLICE_KINDS if k in kinds],
            "missing": [k for k in xt.SLICE_KINDS if k not in kinds],
            "ratio": round(len(kinds.intersection(REQUIRED_SLICE_KINDS)) / len(REQUIRED_SLICE_KINDS), 4),
        }
        for sid, kinds in sorted(seen.items())
    }


def slice_metrics(base: Path, as_of: str, history: list[Path] | None = None) -> tuple[Doc, Doc]:
    """(số đo đọc từ sổ lát và lịch sử xuất, mã lý do cho số `null`, số dòng hỏng, độ phủ loại sự kiện mỗi lát, nguồn gốc
    lịch sử và kết cục các lượt có cost) — SPEC-slice-ledger."""
    events, invalid, origin = merged_events(base, history or [])
    now = xt._deploy_utc(as_of)
    found = {
        "cost_usd_per_slice": cost_per_slice(events),
        "ever_conflicted_pr_rate": conflicted_rate(events),
        "escaped_after_merge": escaped(events, now),
        "lead_time_hours": lead_time_hours(events),
        "cache_tokens": cache_tokens(events),
        "cache_hit_rate": cache_hit_rate(events),
    }
    reasons = {k: why for k, (_, why) in found.items() if why}
    cov = {
        "invalid_lines": invalid,
        "null_or_partial": reasons,
        "per_slice": kind_coverage(events),
        "history": origin,
        "cost_turns": cost_turns(events),
        "cost_observations": cost_observations(events),
        "cache_layers": cache_layers(events),
        "cache_hit_denominator": CACHE_HIT_DENOMINATOR,
    }
    return {k: v for k, (v, _) in found.items()}, cov


# Mức tự chủ đọc từ bằng chứng (SPEC-accessible-multihost §5, T-5116): chỉ tư vấn — không lệnh nào ghi `merge_autonomy`,
# không cổng nào đọc khối này. Thang và điều kiện: `stop-points-and-escalation.md` §"Mức tự chủ L0–L4".
AUTONOMY_SCHEMA = 1
DAY = datetime.timedelta(days=1)
RECENT_DAYS, BASELINE_DAYS = 28, 56  # cửa sổ gần nhất và baseline ngay trước nó
FAST_LANE_MERGES = {False: 200, True: 60}  # theo `--solo` (đội một người)
PRODUCTION_ENVS = ("prod", "production")
REASON_TEXT = {
    "no_source": "chưa có lệnh nào ghi dữ liệu cần",
    "no_events": "có nguồn, chưa có sự kiện",
    "window_short": "dữ liệu chưa phủ đủ cửa sổ",
    "human_only": "phê duyệt của người, máy không đo",
}
NO_SOURCE_TEXT = {
    "fast_lane_clean_merges": "sổ lát chưa ghi làn của PR",
    "weeks_at_l2": "chưa có lịch sử mức đã khai",
    "privilege_violation": "chưa có nguồn ghi vi phạm phân quyền",
}
Measured = tuple[Any, Any, str]  # (giá trị, ngưỡng, mã lý do khi giá trị null)
Run = tuple[str, bool, datetime.datetime | None, datetime.datetime | None]  # (task, xanh?, started, finished)


def _runs(base: Path) -> list[Run]:
    """Dòng hợp lệ của `runs.jsonl` mọi vòng, theo thứ tự ghi (luật đọc `xt.read_runs`: dòng hỏng bị bỏ)."""
    return [
        (r["task"], r["exit_code"] == 0, xt._deploy_utc(r.get("started")), xt._deploy_utc(r.get("finished")))
        for r in xt.read_runs(base)
    ]


def baseline_days(runs: list[Run]) -> tuple[float | None, str]:
    starts = [s for _, _, s, _ in runs if s is not None]
    ends = [f for _, _, _, f in runs if f is not None]
    if not starts or not ends:
        return None, "no_events"
    return round(max(0.0, (max(ends) - min(starts)) / DAY), 2), ""


def first_pass_window(runs: list[Run], now: datetime.datetime) -> tuple[float | None, str]:
    """Như `loop_stats` (xanh ở lượt đầu) nhưng chỉ task có lượt Gate đầu trong 28 ngày trước `now`."""
    starts = [s for _, _, s, _ in runs if s is not None]
    if not starts:
        return None, "no_events"
    if now - min(starts) < RECENT_DAYS * DAY:
        return None, "window_short"
    # Kết cục lượt đầu theo thứ tự ghi (dòng đầu hỏng `started` vẫn giữ lượt đỏ của nó); thời điểm = `started` hợp lệ
    # đầu tiên của task. Task không có `started` hợp lệ nào thì không đặt được vào cửa sổ.
    first: dict[str, bool] = {}
    when: dict[str, datetime.datetime] = {}
    for task, green, started, _ in runs:
        first.setdefault(task, green)
        if started is not None:
            when.setdefault(task, started)
    lo = now - RECENT_DAYS * DAY
    window = [first[task] for task, started in when.items() if lo <= started <= now]
    if not window:
        return None, "no_events"
    return round(sum(window) / len(window), 3), ""


def _event_times(events: list[Doc], kind: str) -> dict[str, datetime.datetime]:
    """{ref: thời điểm sớm nhất} của một loại sự kiện sổ lát."""
    pairs = [(ev["ref"], datetime.datetime.fromisoformat(ev["at"])) for ev in events if ev["kind"] == kind]
    return dict(sorted(pairs, key=lambda p: p[1], reverse=True))  # muộn trước: bản sớm nhất ghi đè sau cùng


def escaped_vs_baseline(events: list[Doc], now: datetime.datetime) -> Measured:
    """Lỗi lọt (`escaped_after_merge`: sự cố trỏ PR trong 14 ngày sau merge) của PR merge trong 28 ngày gần nhất mà cửa
    sổ 14 ngày đã đóng (merge trong (now−28, now−14]), so trung bình mỗi 14 ngày (cùng đơn vị, D-702) của 56 ngày trước đó. Không PR merge
    trong 28 ngày → `no_events`; có nhưng chưa PR nào đóng cửa sổ → `window_short`."""
    merged = _event_times(events, "merged")
    recent_lo, base_lo, window = (
        now - RECENT_DAYS * DAY,
        now - (RECENT_DAYS + BASELINE_DAYS) * DAY,
        ESCAPE_WINDOW_DAYS * DAY,
    )
    recent_prs = [at for at in merged.values() if recent_lo < at <= now]
    if not recent_prs:
        return None, None, "no_events"
    if all(at + window > now for at in recent_prs):
        return None, None, "window_short"
    hits = [
        merged[pr]
        for ev in events
        if ev["kind"] == "incident"
        and isinstance(pr := ev["data"].get("introduced_by"), str)
        and pr in merged
        and merged[pr] <= datetime.datetime.fromisoformat(ev["at"]) <= merged[pr] + window
    ]
    recent = sum(recent_lo < at <= now - window for at in hits)
    baseline = sum(base_lo < at <= recent_lo for at in hits) / (BASELINE_DAYS / ESCAPE_WINDOW_DAYS)  # D-702
    return recent, round(baseline, 4), ""


def _releases(receipts: list[Doc]) -> list[Doc]:
    """Biên nhận là một lần phát hành: bỏ sự kiện canary (chuyển trạng thái, không có `finished`) và biên nhận cài bản
    canary (ngay sau là sự kiện `state: canary` cùng bản) — lần thăng cấp hay quay lui của cổng SLO mới tính (AUD-HAR-769)."""
    after = [*receipts[1:], {}]
    return [
        r
        for r, nxt in zip(receipts, after)
        if r.get("kind") != "canary"
        and not (nxt.get("kind") == "canary" and nxt.get("state") == "canary" and nxt.get("subject") == r["subject"])
    ]


def deploy_coverage(events: list[Doc]) -> str:
    """Dòng phủ của sổ triển khai: biên nhận và sự kiện canary đếm riêng (AUD-HAR-805)."""
    canary = sum(event.get("kind") == "canary" for event in events)
    return f"{xt.DEPLOY_LEDGER}: {len(events) - canary} receipt và {canary} sự kiện canary còn giữ"


def change_failure(receipts: list[Doc], now: datetime.datetime) -> Measured:
    """`rollback_rate` của production trong 28 ngày so với 56 ngày trước đó, theo `finished` của receipt."""
    recent_lo, base_lo = now - RECENT_DAYS * DAY, now - (RECENT_DAYS + BASELINE_DAYS) * DAY
    prod = [
        (at, r["result"] == "rolled_back")
        for r in _releases(receipts)
        if r["env"] in PRODUCTION_ENVS and (at := xt._deploy_utc(r["finished"])) is not None
    ]
    recent = [rolled for at, rolled in prod if recent_lo < at <= now]
    baseline = [rolled for at, rolled in prod if base_lo < at <= recent_lo]
    if not recent:
        return None, None, "no_events"
    if not baseline:
        return None, None, "window_short"
    return round(sum(recent) / len(recent), 4), round(sum(baseline) / len(baseline), 4), ""


def intervention_rate(state: Doc, runs: list[Run], now: datetime.datetime) -> tuple[float | None, str]:
    """Việc chờ người đã gỡ (`resolved[]`) / task có lượt Gate, cùng trong 28 ngày trước `now`."""
    lo = now - RECENT_DAYS * DAY
    tasks = {task for task, _, started, _ in runs if started is not None and lo <= started <= now}
    if not tasks:
        return None, "no_events"
    resolved = [
        item
        for item in xt._interventions(state, "resolved")
        if (at := xt._deploy_utc(item.get("at"))) is not None and lo <= at <= now
    ]
    return round(len(resolved) / len(tasks), 4), ""


def escaped_two_weeks(events: list[Doc], now: datetime.datetime) -> Measured:
    """Đường lùi: số sự cố ở tuần ít hơn trong hai tuần (7 ngày cuộn) gần nhất so trung bình tuần của baseline. Mọi sự cố
    ghi ở sổ lát đều tính, theo thời điểm ghi, kể cả sự cố không khai `--introduced-by` (D-700)."""
    if not events:
        return None, None, "no_events"
    times = list(_event_times(events, "incident").values())
    weeks = [sum(now - (n + 1) * 7 * DAY < at <= now - n * 7 * DAY for at in times) for n in (0, 1)]
    base_lo, base_hi = now - (RECENT_DAYS + BASELINE_DAYS) * DAY, now - RECENT_DAYS * DAY
    baseline = sum(base_lo < at <= base_hi for at in times) / (BASELINE_DAYS / 7)
    return min(weeks), round(baseline, 4), ""


INTERVENTIONS = ("manual_rollback", "halted", "halt_failed")  # kết cục canary tính là can thiệp


def _canary_outcome(event: Doc) -> str:
    """Kết cục của một sự kiện canary đã quyết: `halted`/`halt_failed` (kill switch), `manual_rollback` (`deploy rollback`
    lùi canary), `gate_rollback` (cổng SLO tự lùi) hoặc `promoted`."""
    state = event["state"]
    if state != "rolled_back":
        return str(state)
    return "manual_rollback" if event.get("reason") == "manual" else "gate_rollback"


def deploy_interventions(receipts: list[Doc], now: datetime.datetime) -> Doc:
    """Can thiệp trên đường canary (SPEC-l4-canary §2.5, §9; T-5258) trong 28 ngày trước `now`, theo `decided` của sự kiện
    `kind: canary`: kill switch (`halted`, `halt_failed`) và quay lui tay (`reason: manual`) là can thiệp; `by` đếm theo
    sổ (`human`/`agent`, vắng là `unrecorded` — `deploy rollback` không ghi người bấm). Chỉ để đọc, không vào `eligible`."""
    lo = now - RECENT_DAYS * DAY
    states = dict.fromkeys(("promoted", "gate_rollback", "manual_rollback", "halted", "halt_failed"), 0)
    by = dict.fromkeys(("human", "agent", "unrecorded"), 0)
    for event in receipts:
        if event.get("kind") != "canary" or event.get("state") == "canary":
            continue
        at = xt._deploy_utc(event.get("decided"))
        if at is None or not lo < at <= now:
            continue
        outcome = _canary_outcome(event)
        states[outcome] += 1
        if outcome in INTERVENTIONS:
            by[event.get("by") or "unrecorded"] += 1
    return {"window_days": RECENT_DAYS, "interventions": sum(by.values()), "by": by, "states": states}


def _fixed(measured: tuple[Any, str], threshold: Any) -> Measured:
    return measured[0], threshold, measured[1]


def _check(level: str, cid: str, op: str, measured: Measured) -> Doc:
    value, threshold, reason = measured
    ok = None if value is None else value >= threshold if op == ">=" else value <= threshold
    return {
        "level": level,
        "id": cid,
        "value": value,
        "op": op,
        "threshold": threshold,
        "ok": ok,
        "reason": reason or None,
    }


def _rollback_check(cid: str, measured: Measured) -> Doc:
    value, threshold, reason = measured
    hit = None if value is None else value > threshold
    return {"id": cid, "value": value, "op": ">", "threshold": threshold, "triggered": hit, "reason": reason or None}


def declared_level(base: Path) -> tuple[str | None, list[str]]:
    """Mức khai trong `xt.yaml` (`merge_autonomy_level` ở HEAD: thấp hơn giữa cây làm việc và bản đã commit)."""
    if xt._committed_xt_text(base, "HEAD") is None:
        return None, ["declared: không đọc được xt.yaml đã commit ở HEAD"]
    level, notes = xt.merge_autonomy_level(base, "HEAD")
    return f"L{level}", [f"declared: {note}" for note in notes]


def autonomy(base: Path, as_of: str, state: Doc, receipts: list[Doc], history: list[Path], solo: bool) -> Doc:
    """Khối `autonomy` (SPEC §5.2–5.3): mức khai, mức đủ bằng chứng, từng check; số null kèm lý do, không tính là đạt."""
    now = datetime.datetime.fromisoformat(as_of)
    runs = _runs(base)
    events = merged_events(base, history)[0]
    no_source: tuple[Any, str] = (None, "no_source")
    checks = [
        _check("L1", "baseline_days", ">=", _fixed(baseline_days(runs), BASELINE_DAYS)),
        _check("L1", "first_pass_rate_28d", ">=", _fixed(first_pass_window(runs, now), 0.70)),
        _check("L1", "escaped_vs_baseline", "<=", escaped_vs_baseline(events, now)),
        _check("L2", "fast_lane_clean_merges", ">=", _fixed(no_source, FAST_LANE_MERGES[solo])),
        _check("L3", "weeks_at_l2", ">=", _fixed(no_source, 8)),
        _check("L3", "change_failure_vs_baseline", "<=", change_failure(receipts, now)),
        _check("L3", "intervention_rate", "<=", _fixed(intervention_rate(state, runs, now), 0.15)),
        _check("L4", "governance_approval", "==", (None, True, "human_only")),
    ]
    rollback = [
        _rollback_check("escaped_two_weeks", escaped_two_weeks(events, now)),
        _rollback_check("privilege_violation", (None, None, "no_source")),
    ]
    hits = [c["triggered"] for c in rollback]
    triggered = True if True in hits else None if all(h is None for h in hits) else False
    passed = itertools.takewhile(lambda n: all(c["ok"] is True for c in checks if c["level"] == f"L{n}"), range(1, 5))
    declared, notes = declared_level(base)
    return {
        "schema": AUTONOMY_SCHEMA,
        "advisory": True,
        "declared": declared,
        "eligible": f"L{max(0, len(list(passed)) - (triggered is True))}",
        "as_of": as_of,
        "checks": checks,
        "rollback": {"triggered": triggered, "checks": rollback},
        "deploy_interventions": deploy_interventions(receipts, now),
        "missing": notes
        + [
            f"{c['id']}: {NO_SOURCE_TEXT.get(c['id']) or REASON_TEXT[c['reason']]}"
            for c in checks + rollback
            if c["value"] is None
        ],
    }


def autonomy_line(doc: Doc) -> str:
    """Một dòng chữ (SPEC §5.4); chỉ mã mức và `id` của check — không nhúng giá trị đọc từ tệp."""
    missing = ", ".join(c["id"] for c in doc["checks"] if c["ok"] is None) or "không"
    declared = doc["declared"] or "chưa đọc được"
    return f"Tự chủ (tư vấn): khai {declared} · đủ bằng chứng cho {doc['eligible']} · thiếu: {missing}"


def _flow_inputs(base: Path, args: argparse.Namespace) -> tuple[Doc | None, Doc | None, Doc, Doc | None, Doc, Doc]:
    if not base.is_dir():
        raise ValueError(f"Thư mục dự án không tồn tại: {base}")
    stage = xt.read_stage(base)
    state = xt.read_state(base)
    if state is None and (xt.state_dir(base) / "state.json").exists():
        raise ValueError("state.json không đọc được; khôi phục sổ vòng trước khi chọn bước kế")
    prs = xt._read_prs(args.prs)
    release = {"release": bound_release(base, args.release)}
    objective = xt.NEXT_STEP_OBJECTIVES[int(bool(stage and stage["stage"] == 2))]
    facts = xt.next_step_facts(base, state or {}, xt.AUDIT_STATUS_DEFAULT, prs, objective, release, offline=True)
    facts["release_snapshot"] = release["release"]
    current = {k: stage[k] for k in ("cycle", "stage", "status")} if stage else None
    observed = facts["stage"]
    if current != ({k: observed.get(k) for k in ("cycle", "stage", "status")} if observed else None):
        raise ValueError("Sổ giai đoạn đã thay đổi trong lúc đọc; chạy lại")
    opt = optimization(base, facts["head"])
    log = xt.read_deploy_ledger(base)
    return stage, state, facts, current, opt, log


def current_cycle_request(stage: Doc | None) -> Doc | None:
    """Dấu retry của cycle hiện tại; không phải phê duyệt hoặc quyền điều khiển."""
    if stage is None:
        return None
    for event in reversed(stage["history"]):
        if event.get("cycle") != stage["cycle"] or event.get("event") != "init":
            continue
        if "request_id" not in event:
            return None
        return {key: event[key] for key in ("cycle", "request_id", "reason", "expected_revision")}
    return None


def compact_report(base: Path, args: argparse.Namespace) -> Doc:
    """Ảnh chụp đọc offline; dùng cùng quyết định với report, không dựng báo cáo lịch sử đầy đủ."""
    stage, _, facts, current, opt, log = _flow_inputs(base, args)
    audit = facts["audit"]
    step = next_action(base, stage, facts, opt, log["envs"])
    if xt.read_stage(base) != stage:
        raise ValueError("Sổ giai đoạn đã thay đổi trong lúc đọc; chạy lại")
    return {
        "schema": 1,
        "mode": "compact",
        "observed_at": xt.now_iso(),
        "head": facts["head"],
        "stage": current,
        "stage_revision": xt._stage_revision(stage),
        "stage_cycle_request": current_cycle_request(stage),
        "submission": facts["stage"],
        "user_step": None,  # Chưa có nguồn checkpoint sản phẩm xác thực; không suy từ stage.
        "product_decision": "unknown",
        "remote_authority_verified": False,
        "loop": {k: facts["state"][k] for k in ("rev", "plan", "iterations", "max_iterations", "deadline")},
        "verdict": facts["verdict"],
        "open_must": facts["open_must"],
        "audit_open": audit["open"] if audit["exists"] and not audit["errors"] else None,
        "audit_present": audit["exists"],
        "audit_errors": audit["errors"],
        "next": step,
    }


def report(base: Path, args: argparse.Namespace) -> Doc:
    stage, state, facts, current, opt, log = _flow_inputs(base, args)
    loops = xt.loop_stats(base, all_loops=True)
    samples = loops["runs"]
    episode = (state or {}).get("episode")
    cost = episode.get("cost_usd") if isinstance(episode, dict) else None
    if isinstance(cost, bool) or not isinstance(cost, (float, int)) or not 0 <= cost <= sys.float_info.max:
        cost = None
    as_of = xt.now_iso()
    ledger, ledger_cov = slice_metrics(base, as_of, getattr(args, "slice_history", None))
    waiting = {
        key: elapsed(item.get("at"), as_of) if isinstance(item, dict) else None
        for key, item in xt._deferred(state or {}).items()
    }
    resolved = xt._interventions(state or {}, "resolved")
    stats = xt._xd("metrics", log)
    for m in stats.values():
        if not m["runs"]:
            m["rollback_rate"] = None
    return {
        "schema": 1,
        "observed_at": as_of,
        "stage": current,
        "next": next_action(base, stage, facts, opt, log["envs"]),
        "metrics": {
            "stage_submissions": stage_times(stage["history"], log["events"]) if stage else [],
            "gate_runs": samples,
            "tasks_observed": loops["task_count"],
            "failed_gate_runs": loops["failed_runs"] if samples else None,
            "time_to_first_green_hours": loops["time_to_green_hours"],
            "first_pass_rate": loops["first_pass_rate"],
            "resolved_interventions": len(resolved) if state is not None else None,
            "resolved_human_waits": [
                {"task": item.get("id"), "seconds": elapsed(item.get("deferred_at"), item.get("at"))}
                for item in resolved
            ],
            "pending_human_seconds_by_task": waiting if state is not None else None,
            "reported_ci_episode_cost_usd": cost,
            "deploy_by_env": stats,
            "pr_open_to_merge": pr_lanes(args.merged_prs),
            **ledger,
            "optimization": opt,
        },
        "autonomy": autonomy(
            base,
            as_of,
            state or {},
            log["events"],
            getattr(args, "slice_history", None) or [],
            getattr(args, "solo", False),
        ),
        "coverage": {
            "loop": f".autopilot/runs.jsonl: {samples} lượt Gate hợp lệ còn giữ trên checkout",
            "deploy": deploy_coverage(log["events"]),
            "approval": "Khoảng từ submit tới quyết định tính theo timestamp có UTC của từng lần trình.",
            "cost": "episode.cost_usd chỉ phản ánh phần chi phí sửa CI được khai; chi phí theo lát đọc từ sổ lát.",
            "integration": "Lead time của PR lấy từ --merged-prs; xung đột, lỗi lọt và lead time lát đọc từ sổ lát.",
            "slices": ledger_cov,
            "human": "Thời gian chờ theo từng việc defer → resolve. Việc cũ thiếu timestamp có giá trị null; các việc có thể chờ đồng thời.",
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--prs", help="JSON pr next --json của các PR trong đợt")
    parser.add_argument("--release", help="Báo cáo release-check --json đã chạy")
    parser.add_argument("--merged-prs", type=Path, help="Mảng REST pulls có number, created_at, merged_at và labels")
    parser.add_argument(
        "--slice-history", type=Path, action="append", help="Tệp lịch sử sổ lát đã xuất, đọc cùng sổ cục bộ (lặp được)"
    )
    parser.add_argument("--solo", action="store_true", help="Đội một người: ngưỡng merge làn nhanh của mức L2 là 60")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true")
    output.add_argument(
        "--compact",
        action="store_true",
        help="JSON trạng thái gọn để tiếp tục phiên, không dựng báo cáo lịch sử đầy đủ",
    )
    output.add_argument("--github-summary", action="store_true", help="Markdown tóm tắt ra stdout cho GitHub Actions")
    output.add_argument(
        "--export-slices",
        type=Path,
        metavar="TỆP",
        help="Gộp sổ lát của checkout vào tệp lịch sử (kèm commit) rồi dừng",
    )
    args = parser.parse_args(argv)
    if args.export_slices:
        return _export(args.project.resolve(), args.export_slices)
    if args.compact and (args.merged_prs or args.slice_history or args.solo):
        parser.error("--compact không nhận --merged-prs, --slice-history hoặc --solo")
    try:
        out = compact_report(args.project.resolve(), args) if args.compact else report(args.project.resolve(), args)
    except (ValueError, OSError, RecursionError, xt.StageError, xt.DeployError, xt.TrialRefused) as exc:
        message = (
            "Không thể tổng hợp tiến độ; chạy lại với --json để xem lỗi."
            if args.github_summary
            else f"Không thể đọc luồng: {exc}"
        )
        print(message, file=sys.stderr)
        return 2
    if args.json or args.compact:
        print(json.dumps(out, ensure_ascii=False, allow_nan=False))
    elif args.github_summary:
        print(github_summary(out))
    else:
        print(f"{out['next']['action']} ({out['next']['owner']}) — {out['next']['reason']}")
        print(f"Gate: {out['metrics']['gate_runs']} lượt ghi nhận. Xem số đo và phạm vi dữ liệu bằng --json.")
        print(autonomy_line(out["autonomy"]))
    return 0


def _export(base: Path, out: Path) -> int:
    try:
        doc = export_slices(base, out)
    except (ValueError, OSError) as exc:
        print(f"Không xuất được sổ lát: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(doc, ensure_ascii=False))
    return 0


def github_summary(out: Doc) -> str:
    """Chỉ các token ASCII, giai đoạn và bộ đếm. Không nhúng lý do, tên repo, nội dung PLAN hay PR vào Markdown."""
    stage = out["stage"]["stage"] if out["stage"] else None
    action, owner = (str(out["next"][key]) for key in ("action", "owner"))
    metrics = out["metrics"]

    def count(value: Any) -> str:
        return str(value) if type(value) is int and value >= 0 else "chưa đo"

    def token(value: str) -> str:
        return value if re.fullmatch(r"[a-z][a-z-]{0,39}", value) else "unknown"

    return (
        "### Tiến độ sản phẩm\n\n| Giai đoạn | Bước kế | Phụ trách | Lượt Gate ghi nhận | Gate đỏ |\n"
        "|---|---|---|---|---|\n"
        f"| {count(stage)} | `{token(action)}` | `{token(owner)}` | {count(metrics['gate_runs'])} | {count(metrics['failed_gate_runs'])} |"
        f"\n\n{autonomy_line(out['autonomy'])}"
    )


if __name__ == "__main__":
    sys.exit(main())
