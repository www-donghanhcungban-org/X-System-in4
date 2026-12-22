"""Read-only checks for a deployment handoff. No project commands or external target URL are executed."""

from __future__ import annotations

import argparse
import datetime as dt
import http.client
import json
import math
import posixpath
import re
from functools import cache
from pathlib import Path
from typing import Any, Callable, Iterator, Protocol, cast
from urllib.parse import urlsplit

import xt_ops_setup as ops_setup

Doc = dict[str, Any]


class Core(ops_setup.Core, Protocol):
    COMMIT_SHA_RE: re.Pattern[str]
    GO_NO_GO_DIRS: tuple[str, ...]
    RELEASE_AGENT_NAME: str
    RELEASE_SCHEMAS: tuple[int, ...]
    RELEASE_SIGN_BLUEPRINT: str
    RELEASE_SIGN_STATUS: str
    _parse_plan_lines: Callable[[list[str]], list[Doc]]
    _scan_checks: Callable[[str, str], tuple[list[Doc], list[str]]]
    blueprint_backlog: Callable[[Path, str], Path | None]
    _approval_problem: Callable[[Path, str, str, Doc], str]
    _deploy_sha256: Callable[[Any], bool]
    _deploy_utc: Callable[[Any], dt.datetime | None]
    _go_no_go_docs: Callable[[Path, str], Iterator[tuple[str, str]]]
    _go_no_go_signed: Callable[[str], bool]
    _go_signers: Callable[[str], list[str]]
    _release_artifacts: Callable[[Path], tuple[dict[str, str] | None, list[Doc]]]
    _release_subject: Callable[..., tuple[Doc, str]]
    _release_tree: Callable[[Path], tuple[dict[str, str], str | None, bool]]
    _signed_go_no_go: Callable[[Path], list[tuple[str, str]]]
    _xt_keys: Callable[[Path], dict[str, str]]
    promotion_pending: Callable[[object], bool]
    release_check: Callable[..., Doc]


def _exec_doc_reader(core: Core, root: Path, rev: str) -> tuple[set[str], Callable[[str], str]]:
    def git(*args: str) -> str:
        result = core._git(root, *args)
        if result.returncode:
            raise OSError(result.stderr)
        return result.stdout

    tree = git("ls-tree", "-r", "-z", "--full-tree", rev)
    entries = {path: meta.split() for meta, _, path in (row.partition("\t") for row in tree.split("\0") if row)}

    indirect = {path for path, (mode, _, _) in entries.items() if mode not in {"100644", "100755"}}

    @cache
    def read(path: str) -> str:
        target = Path(path)
        if any(p.as_posix() in indirect for p in (target, *target.parents)):
            raise OSError(f"không đọc được tệp thường: {path}")
        return git("cat-file", "blob", entries[path][2]) if path in entries else ""

    return set(entries), read


def _exec_doc_snapshot(core: Core, root: Path, rev: str, changed: set[str]) -> dict[str, Doc]:
    """Compare committed blobs, including Markdown Git classifies as binary. Never read the working tree."""

    entries, read = _exec_doc_reader(core, root, rev)
    # A binding may change even when the referenced files do not. Look up its committed target on each side.
    result: dict[str, Doc] = {}
    blueprints = {path for path in entries if posixpath.basename(path) == "BLUEPRINT.md"}
    checks_from = blueprints.copy()
    for path in blueprints:
        target = core.blueprint_backlog(Path(path), read(path))
        if target:
            backlog = posixpath.normpath(target.as_posix())
            read(backlog)  # An unchanged symlink could point at an edited document outside this set.
            checks_from.add(backlog)
            if path in changed:
                result[path] = {"backlog": backlog}
    for path in changed & entries:
        surface = result.setdefault(path, {})
        if path in checks_from:
            checks, _ = core._scan_checks(read(path), path)
            if checks:
                surface["checks"] = _id_commands(checks, "cmd")
        if Path(path).match("PLAN*.md"):
            surface.update(_plan_commands(core, read(path)))
    return result


def _plan_commands(core: Core, text: str) -> Doc:
    gates = _id_commands(core._parse_plan_lines(text.splitlines()), "gate")
    return {k: v for k, v in (("gates", gates), ("grants", core.parse_grants(text))) if v}


def _id_commands(rows: list[Doc], key: str) -> list[tuple[str, str | None]]:
    """Keep duplicate IDs in source order, including a missing Gate that could shadow a later one."""
    active = {row["id"] for row in rows if row[key] is not None}
    return sorted(((row["id"], row[key]) for row in rows if row["id"] in active), key=lambda pair: pair[0])


def changed_exec_docs(core: Core, root: Path, sha: str, docs: set[str]) -> set[str]:
    try:
        before = _exec_doc_snapshot(core, root, sha, docs)
        after = _exec_doc_snapshot(core, root, "HEAD", docs)
    except OSError:
        return docs
    return {path for path in docs if before.get(path, {}) != after.get(path, {})}


def report(doc: Doc, as_json: bool) -> None:
    if as_json:
        print(json.dumps(doc, ensure_ascii=False))
        return
    for key, value in doc.items():
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        print(f"{key}: {value}")


def evidence_file(path: str) -> Doc:
    with Path(path).open("rb") as stream:
        raw = stream.read(2 * 1024 * 1024 + 1)
    if len(raw) > 2 * 1024 * 1024:
        raise ValueError("quá giới hạn")
    doc = json.loads(raw)
    if not isinstance(doc, dict):
        raise ValueError("cần một object")
    return doc


def current(core: Core, base: Path, env: str) -> Doc | None:
    state = core.read_deploy_ledger(base)["envs"].get(env, {})
    return cast("Doc | None", state.get("current")) if state.get("unknown") is False else None


def dev_health(url: str) -> str | None:
    """One GET to the configured loopback target, bypassing proxies, credentials, DNS and redirects."""
    try:
        p = urlsplit(url)
        if p.scheme != "http" or p.hostname not in {"127.0.0.1", "::1"} or p.path not in {"", "/"}:
            return None
        if p.username is not None or p.password is not None or p.query or p.fragment:
            return None
        conn = http.client.HTTPConnection(p.hostname, p.port, timeout=3)
        try:
            conn.request("GET", "/healthz", headers={"Accept": "application/json"})
            response = conn.getresponse()
            if response.status != 200:
                return None
            data = json.loads(response.read(4097))
            return (
                cast("str | None", data.get("digest"))
                if isinstance(data, dict) and data.get("status") == "ok"
                else None
            )
        finally:
            conn.close()
    except (OSError, ValueError, http.client.HTTPException, UnicodeError):
        return None


def matches(candidate: Doc, other: Any) -> bool:
    return isinstance(other, dict) and all(candidate.get(k) == other.get(k) for k in ("content", "digest"))


def approved_for_tag(core: Core, base: Path, main: Path, target: str) -> bool:
    """Verify a merged source release in a read-only job. An unsigned version bump waits for its signoff PR."""
    for name in ("VERSION", "xt.yaml"):
        if (base / name).read_bytes() != (main / name).read_bytes():
            raise ValueError(f"{name} đã đổi trên main. Chọn SHA dùng phiên bản và cấu hình phát hành hiện hành.")
    version = (base / "VERSION").read_text(encoding="utf-8").strip()
    if dict(core._go_no_go_docs(base, version)) != dict(core._go_no_go_docs(main, version)):
        raise ValueError(f"Quyết định GO-NO-GO của v{version} đã đổi trên main. Kiểm lại commit có chữ ký hiện hành.")
    release = core.release_check(base, core.RELEASE_SIGN_BLUEPRINT, core.RELEASE_SIGN_STATUS)
    subject = release["subject"]
    if release["head"] != target or subject["head"] != target or not subject["content"]:
        raise ValueError("release-check chưa xác nhận đúng SHA và nội dung ứng viên")
    promotion = release["promotion"]
    if release["go"] and core.promotion_pending(promotion["state"]) and release["human"] == ["go_no_go"]:
        print(f"v{version} đang chờ chữ ký GO-NO-GO. Khi PR ký duyệt merge, workflow sẽ kiểm lại.")
        return False
    if release["verdict"] != "GO" or promotion["state"] != "approved":
        raise ValueError(f"v{version}: {release['verdict']} · {promotion['state']} · {', '.join(promotion['reasons'])}")
    return True


def release_report(base: Path, path: str | None, candidate: Doc, schemas: tuple[int, ...] = ()) -> bool:
    """Báo cáo `release-check --json` đọc lại từ tệp: chỉ nhận schema nơi gọi khai (`schemas`, vắng = không nhận gì —
    T-5416, DE-I05), rồi mới đối chiếu với checkout và subject của ứng viên."""
    if not path:
        return False
    from xt_evidence import release_doc_problem
    from xt_flow import bind_release_document

    try:
        doc = evidence_file(path)
        if release_doc_problem(doc, schemas):
            return False
        bound = bind_release_document(base, doc)
    except (OSError, ValueError):
        return False
    promotion = doc.get("promotion")
    deploy: Doc = next((row for row in doc["rows"] if row["id"] == "deploy"), {})
    return (
        bound["verdict"] == "GO"
        and isinstance(promotion, dict)
        and promotion.get("state") == "approved"
        and matches(candidate, doc.get("subject"))
        and doc["subject"].get("head") == doc.get("head") == candidate["head"]
        and (deploy.get("result"), deploy.get("level")) == ("PASS", "BLOCKER")
    )


def signature_inventory(core: Core, base: Path, origin: ops_setup.Origin, head: str) -> bool:
    if head == origin.sha:
        return True
    if not isinstance(origin.tree_sha, str) or not core.COMMIT_SHA_RE.fullmatch(origin.tree_sha):
        return False
    remote = origin.get(f"git/trees/{origin.tree_sha}?recursive=1")
    if not isinstance(remote, dict) or remote.get("truncated") is not False or not isinstance(remote.get("tree"), list):
        return False

    def covered(path: str) -> bool:
        if not path.startswith(origin.prefix):
            return False
        rel = Path(path.removeprefix(origin.prefix))
        return str(rel.parent) in core.GO_NO_GO_DIRS and rel.match("GO-NO-GO*.md")

    listing = core._git(base, "ls-tree", "-r", "-z", "--full-name", head, "--", ".", env=core._go_git_env())
    if listing.returncode:
        return False
    local = {
        path: entry.split()[2]
        for entry, _, path in (line.partition("\t") for line in listing.stdout.split("\0"))
        if path and covered(path)
    }
    upstream = {}
    for node in remote["tree"]:
        if not isinstance(node, dict) or not isinstance(node.get("path"), str) or not isinstance(node.get("sha"), str):
            return False
        if covered(node["path"]):
            upstream[node["path"]] = node["sha"]
    return local == upstream


def protected_signoff(core: Core, base: Path, origin: ops_setup.Origin, candidate: Doc) -> bool:
    """Re-read the current signature artifact from the remote default branch instead of trusting an exported JSON verdict."""
    docs = core._signed_go_no_go(base)
    if not docs or not origin.sha or not signature_inventory(core, base, origin, candidate["head"]):
        return False
    for path, local in docs:
        signed = origin.file(path)
        if not signed or signed != local or not core._go_no_go_signed(signed):
            return False
        if core._approval_problem(base, path, signed, candidate):
            return False
        agent = any(name.casefold() == core.RELEASE_AGENT_NAME for name in core._go_signers(signed))
        if agent and (origin.cfg or {}).get("release_signoff") != "agent":
            return False
    return True


def rehearsal(core: Core, base: Path, args: argparse.Namespace) -> Doc:
    row, artifacts = core._release_artifacts(base)
    if not row or row["result"] != "PASS" or not artifacts:
        raise ValueError("release_artifacts chưa được build và kiểm")
    tree, head, readable = core._release_tree(base)
    candidate, why = core._release_subject(
        base, artifacts, head, tree_readable=readable, tree_clean=tree["result"] == "PASS"
    )
    if why or not core._deploy_sha256(candidate.get("digest")):
        raise ValueError("không tính được định danh ứng viên")
    dev = current(core, base, "dev")
    if not dev or not matches(candidate, dev.get("subject")):
        raise ValueError("biên nhận dev chưa xác nhận đúng nội dung và artifact")
    local_cfg = core._xt_keys(base)
    url = local_cfg.get("url_dev", "")
    if dev.get("url") != url or dev_health(url) != candidate["digest"]:
        raise ValueError("digest phục vụ ở URL dev cục bộ không khớp")
    origin = ops_setup.Origin(core, base)
    ready = ops_setup.target(origin, args.env)
    local_pass = ops_setup.target_env_pass(core, local_cfg)
    ready["target_env_pass_matches"] = local_pass is not None and local_pass == ops_setup.target_env_pass(
        core, origin.cfg or {}
    )
    ready["declared_secret_names"] = origin.cfg is not None and ops_setup.deploy_secret_status(origin, origin.cfg) in (
        ops_setup.OK,
        ops_setup.SKIP,
    )
    ready["clean_checkout"] = tree["result"] == "PASS"
    relation = origin.get(f"compare/{head}...{origin.sha}") if origin.sha else None
    ready["ancestor"] = isinstance(relation, dict) and relation.get("status") in {"ahead", "identical"}
    ready["release_report"] = release_report(base, args.release, candidate, core.RELEASE_SCHEMAS)
    ready["protected_signoff"] = protected_signoff(core, base, origin, candidate)
    all_ready = all(ready.values())
    return {
        "schema": 1,
        "mode": "rehearsal",
        "environment": args.env,
        "dev_verified": True,
        "deployed_to_target": False,
        "subject": {key: candidate[key] for key in ("head", "content", "digest")},
        "preflight": ready,
        "handoff": "ready_for_pipeline_review" if all_ready else "pending",
        "next": "Kiểm lại release-check, grant và ancestry trong job phát hành của dự án trước khi triển khai."
        if all_ready
        else "Hoàn tất các bằng chứng chưa đạt rồi chạy lại rollout-drill --require-ready.",
    }


def rollout(core: Core, args: argparse.Namespace) -> int:
    if not core.DEPLOY_ENV_NAME.fullmatch(args.env) or args.env == "dev":
        return 2
    base = core.loop_root(core.project_dir())
    try:
        doc = rehearsal(core, base, args)
    except (core.DeployError, OSError, ValueError, TypeError) as exc:
        reason = str(exc) if type(exc) is ValueError and str(exc) in DRILL_FAILURES else "không đọc được bằng chứng"
        report(
            {"schema": 1, "mode": "rehearsal", "dev_verified": False, "deployed_to_target": False, "reason": reason},
            args.json,
        )
        return 1
    report(doc, args.json)
    return int(args.require_ready and doc["handoff"] == "pending")


DRILL_FAILURES = {
    "release_artifacts chưa được build và kiểm",
    "không tính được định danh ứng viên",
    "biên nhận dev chưa xác nhận đúng nội dung và artifact",
    "digest phục vụ ở URL dev cục bộ không khớp",
}


def finite(value: Any) -> bool:
    return type(value) in (float, int) and math.isfinite(value) and value >= 0


def field_metrics(data: Doc) -> Doc:
    requests, errors, p95 = (data.get(key) for key in ("requests", "errors", "p95_ms"))
    if type(requests) is not int or requests < 1 or type(errors) is not int or not 0 <= errors <= requests:
        raise ValueError
    if not finite(p95):
        raise ValueError
    return {"requests": requests, "errors": errors, "error_pct": 100 * (errors / requests), "p95_ms": p95}


def confirmed_after(core: Core, base: Path, env: str, digest: str) -> dt.datetime:
    ledger = core.read_deploy_ledger(base)
    slot = ledger["envs"].get(env, {})
    if slot.get("unknown") is not False or (slot.get("current") or {}).get("served_digest") != digest:
        raise ValueError
    # Sự kiện `kind: canary` (SPEC-l4-canary §2.6) là chuyển trạng thái, không phải biên nhận chạy deploy.
    receipts = (item for item in reversed(ledger["events"]) if item.get("kind") != "canary")
    event: Doc = next((item for item in receipts if item["env"] == env), {})
    when = core._deploy_utc(event.get("finished"))
    if event.get("result") not in {"deployed", "rolled_back"} or event.get("served_digest") != digest or not when:
        raise ValueError
    return when


def field_window(core: Core, data: Doc, deployed: dt.datetime, max_age: float | None) -> Doc:
    start, end, exported = (core._deploy_utc(data.get(key)) for key in ("started", "finished", "exported_at"))
    now = dt.datetime.now(dt.timezone.utc)
    if not start or not end or not exported or not (deployed <= start < end <= exported <= now):
        raise ValueError
    if max_age is not None and (now - end).total_seconds() / 3600 > max_age:
        raise ValueError
    return {"started": start.isoformat(), "finished": end.isoformat(), "exported_at": exported.isoformat()}


def field_check(core: Core, args: argparse.Namespace) -> int:
    if not core.DEPLOY_ENV_NAME.fullmatch(args.env) or not finite(args.max_p95_ms) or not finite(args.max_error_pct):
        return 2
    if (
        args.max_error_pct > 100
        or args.max_p95_ms == 0
        or (args.max_age_hours is not None and not finite(args.max_age_hours))
    ):
        return 2
    try:
        data = evidence_file(args.field)
        source = data.get("source")
        if (
            data.get("env") != args.env
            or not isinstance(source, str)
            or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", source)
        ):
            raise ValueError
        digest = data.get("digest")
        if not isinstance(digest, str) or not core._deploy_sha256(digest):
            raise ValueError
        deployed = confirmed_after(core, core.loop_root(core.project_dir()), args.env, digest)
        metrics = field_metrics(data)
        window = field_window(core, data, deployed, args.max_age_hours)
    except (core.DeployError, OSError, ValueError, OverflowError):
        report(
            {"schema": 1, "verdict": "invalid_evidence", "next": "Xuất lại cửa sổ đo cho receipt hiện tại."}, args.json
        )
        return 1
    limits = {"p95_ms": args.max_p95_ms, "error_pct": args.max_error_pct}
    breaches = [key for key, limit in limits.items() if metrics[key] > limit]
    report(
        {
            "schema": 1,
            "env": args.env,
            "digest": digest,
            "provenance": "operator_supplied_export",
            "window": window,
            "metrics": metrics,
            "limits": limits,
            "breaches": breaches,
            "verdict": "regression" if breaches else "pass",
            "next": "Mở sự cố cho digest này, ghi cửa sổ đo vào task sửa lỗi và bổ sung test hồi quy trước phát hành lại."
            if breaches
            else "Tiếp tục thu thập cửa sổ SLO theo RUNBOOK.",
        },
        args.json,
    )
    return int(bool(breaches))
