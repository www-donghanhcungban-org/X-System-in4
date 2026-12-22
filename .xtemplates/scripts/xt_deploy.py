"""Verify configured deployments against the remote default branch and retain read-back artifacts."""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
import re
import shutil
import sys
import tempfile
from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager, ExitStack, suppress
from functools import cache
from pathlib import Path
from time import monotonic, sleep
from typing import Any, Callable, Protocol
from urllib.parse import urlsplit

import xt_ops_setup
import xt_release_ops

Doc = dict[str, Any]


class Core(xt_release_ops.Core, Protocol):
    DEPLOY_LEDGER: str
    DEPLOY_ENV_DROP: frozenset[str]
    DEPLOY_ENV_DROP_PREFIX: tuple[str, ...]
    DEPLOY_ENV_SYSTEM: tuple[str, ...]
    GO_GIT_KEEP_ENV: tuple[str, ...]
    DEPLOY_ENV_NAME: re.Pattern[str]
    _go_git: Callable[..., str]
    _validate_deploy_ledger: Callable[[Any], Doc]
    _deploy_subject_ok: Callable[[Any], bool]
    _autonomy: Callable[..., tuple[int, list[str]]]
    now_iso: Callable[[], str]
    DevGuardDenied: type[Exception]
    guard_blocks: Callable[..., list[str]]
    gate_noop: Callable[[str], bool]
    deploy_command_env: Callable[..., dict[str, str]]
    update_state: Callable[..., Doc]
    _deploy_mutation_gate: Callable[..., Callable[[str], None]]
    _dev_install: Callable[[Any, Doc], bool]
    _dev_restore: Callable[[Any, Doc, bool], bool]
    _dev_write: Callable[[Path, Doc], None]
    _dev_preflight: Callable[[Path, str, dict[str, str]], int]
    _dev_lock: Callable[[Path, str], AbstractContextManager[Path]]
    _deploy_authorized_head: Callable[..., str]
    _deploy_commands: Callable[[dict[str, str], str], dict[str, str]]
    _prepare_configured: Callable[..., str | None]
    _slices: Callable[[], Any]
    agent_session: Callable[[], bool]
    DevPreview: Callable[..., Any]
    _ReleaseTreeError: type[Exception]


# Danh sách khai tường minh cho phép một số tuỳ chọn trình thông dịch đã bị lọc khỏi môi trường thừa kế.
_ENV_NEVER = frozenset({"BASH_ENV", "ENV", "SHELLOPTS", "BASHOPTS", "PS4"})
_ENV_NEVER_PREFIX = ("LD_", "DYLD_", "BASH_FUNC_", "XT_DEPLOY_", "XT_CANARY_")  # biến khung đặt, không qua (D-749)
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_NULL_MARKERS = ("null", "Null", "NULL", "~")
# Nối `DEPLOY_ENV_DROP` của xt.py (AUD-HAR-479; đặt ở đây vì trần dòng): biến khiến công cụ chạy lệnh hoặc nạp mã do phiên
# chỉ định. Vẫn là danh sách chặn, không thể đầy đủ: hàng rào đủ là khai `deploy_env_pass` (chỉ tên đã khai mới qua).
_ENV_HOOKS = frozenset(
    {"SSH_ASKPASS", "SSH_ASKPASS_REQUIRE", "SUDO_ASKPASS", "RSYNC_RSH", "LESSOPEN", "LESSCLOSE", "ZDOTDIR"}
    | {"OPENSSL_CONF", "OPENSSL_CONF_INCLUDE", "OPENSSL_MODULES", "OPENSSL_ENGINES", "GNUMAKEFLAGS"}
    | {"CLASSPATH", "JAVA_OPTS", "MAVEN_OPTS", "MAVEN_ARGS", "GRADLE_OPTS", "SBT_OPTS", "BUN_OPTIONS"}
    | {"PHPRC", "PHP_INI_SCAN_DIR", "DOTNET_STARTUP_HOOKS", "DOTNET_ADDITIONAL_DEPS"}
)
# npm đọc `npm_config_*` không phân biệt hoa thường, `_` như `-`; khoá khác của npm (registry, cafile…) vẫn qua.
_ENV_NPM_HOOK = re.compile(r"p?npm_config_(?:node[_-]options|script[_-]shell|shell|git|node[_-]gyp)", re.IGNORECASE)
# Biến hệ thống nối `DEPLOY_ENV_SYSTEM` (AUD-HAR-480): proxy và CA của máy chạy. Có thì qua; vắng không phải lỗi dù đã khai.
_ENV_NETWORK = (
    *("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY", "http_proxy", "https_proxy", "all_proxy", "no_proxy"),
    *("SSL_CERT_FILE", "SSL_CERT_DIR", "NODE_EXTRA_CA_CERTS", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"),
    *("AWS_CA_BUNDLE", "PIP_CERT"),
)


def _check_env_names(core: Core, names: Sequence[str]) -> None:
    for name in names:
        forbidden_git = name.startswith("GIT_") and name not in core.GO_GIT_KEEP_ENV
        if (
            not _ENV_NAME.fullmatch(name)
            or name in _NULL_MARKERS
            or name in _ENV_NEVER
            or name.startswith(_ENV_NEVER_PREFIX)
            or forbidden_git
        ):
            raise core.DeployError(f"xt.yaml: deploy_env_pass có tên không hợp lệ hoặc không được phép qua: {name}")


def env_pass_names(core: Core, value: str) -> tuple[str, ...]:
    names = tuple(dict.fromkeys(name for name in re.split(r"[\s,]+", value) if name))
    _check_env_names(core, names)
    return names


def _inherit_blocked(core: Core, name: str) -> bool:
    return (
        name in core.DEPLOY_ENV_DROP
        or name in _ENV_HOOKS
        or name.startswith((*core.DEPLOY_ENV_DROP_PREFIX, "CORECLR_"))
        or _ENV_NPM_HOOK.fullmatch(name) is not None
    )


@cache
def note_dropped(names: tuple[str, ...]) -> None:
    """Nêu TÊN biến bị bỏ (không giá trị), một lần mỗi tiến trình: biến có thể do nền tảng đặt (proxy, truststore trong
    `JAVA_TOOL_OPTIONS`/`NODE_OPTIONS`) nên không bỏ im lặng (AUD-HAR-479). stderr hỏng không được dừng lần triển khai."""
    if names:
        with suppress(OSError, ValueError):
            print(
                f"⚠ lệnh triển khai không thừa kế các biến: {', '.join(names)} — cần biến nào thì khai `deploy_env_pass`",
                file=sys.stderr,
            )


def command_env(core: Core, environ: Mapping[str, str], names: Sequence[str] | None) -> dict[str, str]:
    """Môi trường dùng chung cho deploy, smoke, digest và rollback. Chỉ nêu tên khi thiếu biến. PATH, HOME, TMPDIR là của
    phiên chạy, khác `trial_env` của phép đo (PATH cố định, HOME từ passwd): lệnh cần công cụ và cấu hình của tài khoản."""
    if names is None:
        blocked = {k for k in environ if _inherit_blocked(core, k)}
        shown = (k for k in blocked if _ENV_NAME.fullmatch(k) and not k.startswith(("XT_DEPLOY_", "XT_CANARY_")))
        note_dropped(tuple(sorted(shown)))
        return {k: v for k, v in environ.items() if k not in blocked}
    _check_env_names(core, names)
    missing = [name for name in names if name not in environ and name not in _ENV_NETWORK]
    if missing:
        raise core.DeployError(f"deploy_env_pass khai {', '.join(missing)} nhưng môi trường chạy không có biến đó")
    return {k: environ[k] for k in (*core.DEPLOY_ENV_SYSTEM, *_ENV_NETWORK, *names) if k in environ}


def receipt_url(value: str) -> str | None:
    if not value:
        return None
    url = urlsplit(value)
    if url.scheme not in {"http", "https"} or not url.hostname or url.username is not None or url.query or url.fragment:
        raise ValueError("url môi trường phải là HTTP(S), không chứa thông tin đăng nhập, query hoặc fragment")
    return value


def artifact_root(state: Path, digest: str) -> Path:
    root = state / "artifacts" / digest
    if root.resolve() != root:
        raise ValueError("thư mục lưu artifact đi qua symlink")
    return root


def artifact_file(root: Path, name: str) -> Path:
    path = root / name
    if (
        not name
        or Path(name).is_absolute()
        or Path(name).as_posix() != name
        or ".." in Path(name).parts
        or path.resolve() != path
        or not path.is_relative_to(root)
        or ".git" in Path(name).parts
    ):
        raise ValueError("đường dẫn artifact phải là file tương đối trong dự án")
    return path


def verify_artifacts(root: Path, digest: str, arts: list[Doc]) -> None:
    manifest = hashlib.sha256()
    names = set()
    for item in sorted(arts, key=lambda a: a["path"]):
        name = item["path"]
        path = artifact_file(root, name)
        if name in names or not path.is_file():
            raise ValueError("thiếu hoặc trùng artifact đã lưu")
        names.add(name)
        with path.open("rb") as stream:
            observed = hashlib.file_digest(stream, "sha256").hexdigest()
        if observed != item["sha256"]:
            raise ValueError("artifact đã lưu sai SHA-256")
        manifest.update(f"{name}\0{observed}\n".encode())
    if not names or manifest.hexdigest() != digest:
        raise ValueError("bộ artifact đã lưu không khớp digest receipt")


def retain_artifacts(base: Path, state: Path, digest: str, arts: list[Doc]) -> None:
    final = artifact_root(state, digest)
    if not final.exists():
        final.parent.mkdir(mode=0o700, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=final.parent) as temp:
            dest = Path(temp) / "candidate"
            for item in arts:
                source = artifact_file(base, item["path"])
                target = artifact_file(dest, item["path"])
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                if not source.is_file():
                    raise ValueError("artifact nguồn không phải file")
                shutil.copyfile(source, target)
            verify_artifacts(dest, digest, arts)
            dest.rename(final)
    verify_artifacts(final, digest, arts)


def clean_adapter_checkout(core: Core, base: Path, destination: Path, head: str) -> Path:
    """Run promoted commands from the reviewed Git tree. Ignored files in the build checkout are not executable inputs."""
    tree = (
        destination.resolve() / "source"
    )  # TMPDIR có thể là symlink (macOS /var → /private/var): kiểm đường dẫn cần bản đã resolve
    core._go_git(
        destination,
        "không tạo được checkout của adapter",
        "clone",
        "-q",
        "--no-local",
        "--no-checkout",
        "--template=",
        "--",
        str(base),
        str(tree),
    )
    core._go_git(
        tree, "không đọc được commit adapter", "-c", "core.hooksPath=/dev/null", "checkout", "-q", "--detach", head
    )
    return tree


def materialize_artifacts(saved: Path, checkout: Path, paths: tuple[str, ...]) -> None:
    for name in paths:
        dest = artifact_file(checkout, name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(artifact_file(saved, name), dest)


def production_authority(core: Core, base: Path, env: str, head: str, ledger: Doc) -> xt_ops_setup.Origin:
    clean, actual, readable = core._release_tree(base)
    if not readable or clean["result"] != "PASS" or actual != head:
        raise ValueError("production cần checkout sạch, đúng HEAD")
    return remote_authority(core, base, env, head, ledger["envs"], (base / "xt.yaml").read_text(encoding="utf-8"))


def remote_authority(core: Core, base: Path, env: str, head: str, envs: Doc, config_text: str) -> xt_ops_setup.Origin:
    origin = xt_ops_setup.Origin(core, base)
    target = xt_ops_setup.target(origin, env)
    if not target["remote_grant"]:
        raise ValueError(f"thiếu grant deploy env={env} trên nhánh mặc định của origin")
    if not target["target_adapter"] or origin.file("xt.yaml") != config_text:
        raise ValueError("cấu hình adapter không khớp nhánh mặc định hiện hành")
    relation = origin.get(f"compare/{head}...{origin.sha}")
    if not isinstance(relation, dict) or relation.get("status") not in {"ahead", "identical"}:
        raise ValueError("HEAD chưa nằm trong nhánh chính của remote")
    upstream = origin.file(core.DEPLOY_LEDGER)
    if upstream is None or core._validate_deploy_ledger(json.loads(upstream))["envs"] != envs:
        raise ValueError("sổ triển khai chưa khớp nhánh chính của remote")
    return origin


def approve_candidate(core: Core, base: Path, env: str, subject: Doc, ledger: Doc) -> None:
    dev = ledger["envs"].get("dev", {}).get("current")
    if not dev or dev["result"] != "deployed" or not xt_release_ops.matches(subject, dev["subject"]):
        raise ValueError("dev.current chưa xác nhận đúng content và digest của ứng viên")
    report = core.release_check(base, core.RELEASE_SIGN_BLUEPRINT, core.RELEASE_SIGN_STATUS)
    if (
        report["verdict"] != "GO"
        or report["promotion"]["state"] != "approved"
        or any(report["subject"].get(k) != v for k, v in subject.items())
    ):
        raise ValueError("promotion chưa approved cho đúng HEAD, content và digest")
    origin = production_authority(core, base, env, subject["head"], ledger)
    if not xt_release_ops.protected_signoff(core, base, origin, subject):
        raise ValueError("chữ ký GO cho ứng viên không còn hiệu lực trên nhánh mặc định")


def print_status(core: Core, ledger: Doc) -> None:
    """Đầu ra chữ của `deploy status` (chuyển từ xt.py, D-740)."""
    if not ledger["envs"]:
        print("Chưa có biên nhận triển khai.")
    for env, state in sorted(ledger["envs"].items()):
        if state["unknown"]:
            print(f"{env}: chưa rõ bản đang phục vụ")
        elif state["current"] is None:
            print(f"{env}: chưa có biên nhận")
        else:
            current = state["current"]
            print(f"{env}: {current['result']} {current['subject']['digest']}")


def metrics(core: Core, ledger: Doc) -> dict[str, Doc]:
    """Tính số liệu từ các biên nhận còn giữ trong sổ, theo cùng bộ lọc với đầu ra trạng thái; sự kiện canary không phải
    một lần chạy deploy nên không tính ở đây."""
    grouped: dict[str, list[Doc]] = {name: [] for name in ledger["envs"]}
    for receipt in ledger["events"]:
        if receipt.get("kind") != CANARY_KIND:
            grouped.setdefault(receipt["env"], []).append(receipt)
    return {
        name: {
            "runs": len(events),
            "rollback_rate": sum(event["result"] == "rolled_back" for event in events) / len(events) if events else 0.0,
            "durations_seconds": [
                (
                    datetime.datetime.fromisoformat(event["finished"])
                    - datetime.datetime.fromisoformat(event["started"])
                ).total_seconds()
                for event in events
            ],
        }
        for name, events in grouped.items()
    }


def dev_receipt(core: Core, candidate: Doc, artifacts: list[Doc], prior: str) -> Doc:
    """Biên nhận khởi đầu của một lần chạy; `env`/`url` của môi trường cấu hình riêng ghi đè sau (chuyển từ xt.py)."""
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    on_ci = os.environ.get("GITHUB_ACTIONS") == "true" and run_id.isdecimal()
    return {
        "env": "dev",
        "subject": candidate,
        "artifacts": artifacts,
        "started": core.now_iso(),
        "previous_digest": prior or None,
        "url": "http://127.0.0.1:4317",
        "deploy": None,
        "rollback": None,
        "smoke": None,
        "served_digest": None,
        "runner": {
            "kind": "ci" if on_ci else "local",
            "run_id": run_id if on_ci else None,
            "run_url": f"https://github.com/{repo}/actions/runs/{run_id}"
            if on_ci and re.fullmatch(r"[\w.-]+/[\w.-]+", repo)
            else None,
        },
        "session": None,
    }


# Canary (SPEC-l4-canary, ADR-0136): xt.py chỉ giữ móc (sổ nhận `envs.<E>.canary` và sự kiện `kind: canary`, rẽ nhánh
# ở `_dev_execute`, khoá gác theo tiền tố ở HARD_GATED_PREFIXES); hình dạng, trình tự và cổng SLO nằm ở đây (D-740).
CANARY_KIND = "canary"
CANARY_STATES = ("canary", "promoted", "rolled_back", "halted", "halt_failed")
# Bản mới có thể còn nhận lưu lượng: `deploy rollback` lùi theo đường canary (`XT_DEPLOY_MODE=canary`, về bản cũ) — kể cả
# sau `halt_failed`, khi halt không gọi lại được (§2.5: không đang `canary` → exit 2); biên nhận cài vẫn được giữ.
CANARY_OPEN = ("canary", "halt_failed")
CANARY_REASONS = ("slo_p95", "slo_error", "unknown_metrics", "shift_failed", "smoke_failed", "expired", "manual", None)
CANARY_FIELDS = frozenset(
    {"state", "subject", "percent", "window_minutes", "started", "decided", "reason", "by", "thresholds"}
)
CANARY_OPTIONAL = frozenset({"served_percent"})  # AUD-HAR-811: phần lưu lượng đã đặt, chỉ có khi khác `percent`
CANARY_THRESHOLDS = frozenset({"p95_ms", "error_pct", "min_requests"})


def _whole(value: Any, low: int, high: int) -> bool:
    return type(value) is int and low <= value <= high


def deploy_codes(core: Core, result: str) -> tuple[type, ...]:
    """Kiểu `deploy.exit_code` nhận theo `result` (SPEC-factory-deploy §5, AUD-HAR-877): `null` = lệnh không chạy, chỉ khi lùi."""
    return (int, type(None)) if result in ("rolled_back", "rollback_failed") else (int,)


def _positive(value: Any) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def _thresholds_problem(value: Any) -> str:
    if not isinstance(value, dict) or value.keys() != CANARY_THRESHOLDS:
        return "`thresholds` cần `p95_ms`, `error_pct` và `min_requests`"
    error = value["error_pct"]
    if not _positive(value["p95_ms"]) or not _positive(error) or error > 100:
        return "`thresholds` cần `p95_ms` > 0 và `error_pct` trong (0, 100]"
    return "" if _whole(value["min_requests"], 1, sys.maxsize) else "`thresholds.min_requests` cần số nguyên ≥ 1"


def canary_problem(core: Core, canary: Any) -> str:
    """`envs.<E>.canary` (SPEC-l4-canary §2.6): null hoặc object đúng hình; "" = hợp lệ."""
    if canary is None:
        return ""
    if not isinstance(canary, dict) or not CANARY_FIELDS <= canary.keys() <= CANARY_FIELDS | CANARY_OPTIONAL:
        return "canary cần đúng các trường của SPEC-l4-canary §2.6"
    if canary["state"] not in CANARY_STATES or not core._deploy_subject_ok(canary["subject"]):
        return "canary có `state` hoặc `subject` sai"
    full = canary["state"] == "promoted"  # D-742: thăng cấp xong thì bản mới nhận 100%
    if not _whole(canary["percent"], 100 if full else 1, 100 if full else 50):
        return "canary cần `percent` 1–50 (100 khi `promoted`)"
    if "served_percent" in canary and not (canary["state"] == "canary" and _whole(canary["served_percent"], 100, 100)):
        return "canary chỉ nhận `served_percent` = 100 (số nguyên) khi đang `canary`"
    if not _whole(canary["window_minutes"], 1, 1440):
        return "canary cần `window_minutes` 1–1440"
    if canary["reason"] not in CANARY_REASONS or canary["by"] not in ("human", "agent", None):
        return "canary có `reason` hoặc `by` sai"
    return _decision_problem(core, canary) or _thresholds_problem(canary["thresholds"])


def _decision_problem(core: Core, canary: Doc) -> str:
    """AUD-HAR-764: `decided` null đúng khi đang `canary` và không sớm hơn `started`; `reason` có đúng khi `rolled_back`."""
    started, decided = core._deploy_utc(canary["started"]), canary["decided"]
    when = None if decided is None else core._deploy_utc(decided)
    if started is None or (decided is not None and when is None):
        return "canary cần `started`/`decided` dạng UTC ISO 8601"
    if (when is None) != (canary["state"] == "canary") or (when is not None and when < started):
        return "canary cần `decided` null khi và chỉ khi đang `canary`, và không sớm hơn `started`"
    if (canary["reason"] is None) == (canary["state"] == "rolled_back"):
        return "canary cần `reason` khi và chỉ khi `rolled_back`"
    return ""


CANARY_METRICS = ("requests", "errors", "p95_ms")


def _observed_problem(observed: Doc) -> str:
    """Số đo đã kiểm của sự kiện (D-742): vắng cả ba hoặc đủ cả ba, cùng luật số đo field (`field_metrics`)."""
    if not observed:
        return ""
    try:
        if observed.keys() != set(CANARY_METRICS):
            raise ValueError
        xt_release_ops.field_metrics(observed)
    except ValueError:
        return "sự kiện canary cần đủ `requests`, `errors`, `p95_ms` hợp lệ hoặc vắng cả ba"
    return ""


def canary_event_problem(core: Core, event: Doc) -> str:
    """Sự kiện `kind: canary` trong `events`: một lần chuyển trạng thái, cùng hình `envs.<E>.canary` kèm `env` (khác
    `dev`, §2.1) và, khi cổng SLO đã đọc được, số đo đã kiểm (chỉ ở đây, không ở object — D-742)."""
    env = event.get("env")
    if not isinstance(env, str) or not core.DEPLOY_ENV_NAME.fullmatch(env) or env == "dev":
        return "sự kiện canary cần `env` hợp lệ, khác dev"
    observed = {key: value for key, value in event.items() if key in CANARY_METRICS}
    problem = _observed_problem(observed) or canary_problem(
        core, {key: value for key, value in event.items() if key not in ("kind", "env", *CANARY_METRICS)}
    )
    if not problem and observed and event["decided"] is None:
        return "sự kiện canary chỉ có số đo khi đã quyết"
    return problem


CANARY_KEYS = frozenset(
    {"canary_envs", "canary_percent", "canary_window_minutes"}
    | {"canary_slo_p95_ms", "canary_slo_error_pct", "canary_slo_min_requests"}
)
CANARY_ENV_KEY = re.compile(r"canary_(?:shift|metrics)_([a-z][a-z0-9]{0,15})")


def _canary_keys_problem(core: Core, config: Mapping[str, str], names: Sequence[str]) -> str:
    """Khoá `canary_*` sai (S-809, §6): tên môi trường trong `canary_envs` (tách như `deploy_envs`: khoảng trắng) phải
    khớp `DEPLOY_ENV_NAME`, nằm trong `deploy_envs`, khác `dev`; khoá `canary_*` không thuộc §2.1 bị từ chối, không lặng
    lẽ bỏ qua (khoá thêm sau phải được khung nhận ra trước khi có hiệu lực)."""
    deploy_envs = config.get("deploy_envs", "").split()
    bad = [n for n in names if not core.DEPLOY_ENV_NAME.fullmatch(n) or n == "dev" or n not in deploy_envs]
    if bad:
        return f"`canary_envs` có {', '.join(bad)} — mỗi tên cách nhau khoảng trắng, nằm trong `deploy_envs`, khác dev"
    unknown = sorted(
        k for k in config if k.startswith("canary_") and k not in CANARY_KEYS and not CANARY_ENV_KEY.fullmatch(k)
    )
    if unknown:
        return f"khoá canary không nhận ra (SPEC-l4-canary §2.1): {', '.join(unknown)}"
    # S-819 (AUD-HAR-803): khoá theo env ngoài `canary_envs` là ý định canary chưa khai — từ chối, không bỏ qua.
    outside = sorted(k for k in config if (m := CANARY_ENV_KEY.fullmatch(k)) and m.group(1) not in names)
    return (
        f"khoá {', '.join(outside)} không thuộc `canary_envs` — thêm env vào canary_envs hoặc xoá khoá"
        if outside
        else ""
    )


_DECIMAL = re.compile(r"(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,6})?")


def _canary_number(config: Mapping[str, str], key: str, ok: Callable[[float], bool]) -> Any:
    """Số thập phân không dấu (không `nan`/`inf`/mũ); số nguyên giữ kiểu int để sổ ghi đúng giá trị khai."""
    raw = config.get(key, "")
    value = (float(raw) if "." in raw else int(raw)) if _DECIMAL.fullmatch(raw) else None
    if value is None or not ok(value) or (key in _CANARY_WHOLE and type(value) is not int):
        raise ValueError(key)
    return value


_CANARY_WHOLE = frozenset({"canary_percent", "canary_window_minutes", "canary_slo_min_requests"})


def _canary_settings(core: Core, env: str, config: Mapping[str, str]) -> Doc:
    """Khoá bắt buộc của §2.1 cho `env` (S-809): thiếu, ngoài khoảng hay lệnh rỗng → exit 2 nêu khoá."""
    commands = {name: config.get(f"canary_{name}_{env}", "") for name in ("shift", "metrics")}
    try:
        settings = {
            "percent": _canary_number(config, "canary_percent", lambda v: 1 <= v <= 50),
            "window_minutes": _canary_number(config, "canary_window_minutes", lambda v: 1 <= v <= 1440),
            "thresholds": {
                "p95_ms": _canary_number(config, "canary_slo_p95_ms", lambda v: v > 0),
                "error_pct": _canary_number(config, "canary_slo_error_pct", lambda v: 0 < v <= 100),
                "min_requests": _canary_number(config, "canary_slo_min_requests", lambda v: v >= 1),
            },
        }
    except ValueError as exc:
        raise core.DeployError(f"xt.yaml: khoá `{exc}` thiếu hoặc sai khoảng (SPEC-l4-canary §2.1)") from None
    empty = [f"canary_{name}_{env}" for name, cmd in commands.items() if core.gate_noop(cmd)]
    if empty:
        raise core.DeployError(f"xt.yaml: `{empty[0]}` rỗng hoặc không làm gì (SPEC-l4-canary §2.1)")
    return {**settings, **commands}


_CANARY_ANY = re.compile(r"canary[_-]", re.IGNORECASE)


def _canary_off_problem(core: Core, config: Mapping[str, str]) -> None:
    """`canary_envs` trống (hoặc `~`/`null`/`[]`) mà còn khoá canary khác — kể cả tên gõ sai (`canary_env`, `canary-envs`)
    hay khoá theo env (`canary_shift_edge`) → từ chối: dự án đã định bật canary, không lặng lẽ đi đường cũ lên thẳng 100%
    (D-746, S-819, AUD-HAR-766). Không có khoá canary nào thì y hệt cũ (S-816)."""
    stray = sorted(key for key in config if _CANARY_ANY.match(key) and key != "canary_envs")
    if stray:
        raise core.DeployError(
            f"xt.yaml: `canary_envs` trống nhưng còn khoá {', '.join(stray)} — xoá mọi khoá canary_* để tắt canary "
            "hoặc sửa canary_envs"
        )


def canary_config(core: Core, env: str, config: Mapping[str, str], slot: Doc) -> Doc | None:
    """Cấu hình canary đã kiểm khi `env` thuộc `canary_envs`; None = đường deploy cũ (canary_envs trống hoặc không có
    `env`, S-816). Gọi sau `_deploy_authorized_head`: mọi env khác `dev` đã qua `remote_authority` và `config` (đọc trước
    khoá) phải trùng xt.yaml ở nhánh chính vừa xác thực — khoá ở đây là khoá nhánh chính (§2.1, S-808). Đang có canary →
    từ chối (S-810), kể cả sau `halt_failed` (bản mới có thể còn nhận lưu lượng; D-898) — kiểm cả khi env đã bỏ canary.
    `canary_envs` có giá trị thì khoá phải đúng ở mọi mức và mọi env (§6: exit 2 trước khi đụng đích).
    `env` thuộc `canary_envs` mà mức dưới L4 → từ chối, không lặng lẽ lên thẳng 100% (D-741, S-817)."""
    state = (slot.get("canary") or {}).get("state")
    if state == "canary":
        raise core.DeployError(f"{env} đang có canary chạy — quyết bằng `deploy canary` hoặc dừng bằng `deploy halt`")
    if state == "halt_failed":
        raise core.DeployError(
            f"{env}: `deploy halt` trước đã hỏng (halt_failed), bản canary có thể còn nhận lưu lượng — gỡ bằng "
            f"`deploy rollback --env {env}` trước rồi mới `deploy run`"
        )
    raw = config.get("canary_envs", "").strip()
    names = [] if raw in (*_NULL_MARKERS, "[]") else raw.split()
    if not names:
        _canary_off_problem(core, config)
        return None
    problem = _canary_keys_problem(core, config, names)
    if problem:
        raise core.DeployError(f"xt.yaml: {problem}")
    if env not in names:
        return None
    level = core._autonomy(dict(config))[0]
    if level < 4:
        raise core.DeployError(
            f"{env} thuộc `canary_envs` nhưng mức tự chủ là L{level} — canary chỉ chạy ở L4 (D-741): bỏ {env} khỏi "
            "`canary_envs` hoặc nâng `merge_autonomy` lên L4 (người merge); không triển khai thẳng 100%"
        )
    return _canary_settings(core, env, config)


def _canary_shift(core: Core, driver: Any, config: Doc) -> int | None:
    """`canary_shift_<E>` (§2.3 bước 3) chạy trong checkout đã duyệt, sau khi kiểm lại quyền như mọi tác động lên đích;
    kiểm hỏng (grant bị thu, chữ ký đổi) tính như lệnh hỏng để quay lui ngay. Đầu ra không lưu."""
    try:
        driver.before_effect("deploy")  # "deploy": kiểm cả quyền remote lẫn chữ ký GO trên nhánh chính (AUD-HAR-801)
    except (OSError, ValueError, core.DeployError):
        return None  # lệnh không chạy: biên nhận không khai mã thoát (AUD-HAR-811)
    driver.touched = True  # từ đây đích có thể đã đổi: lần lùi sau không được coi là "chưa đụng đích"
    env = core.deploy_command_env(os.environ, driver.env_pass)
    env.update(
        XT_DEPLOY_ENV=driver.environment,
        XT_DEPLOY_STATE=str(driver.state),
        XT_DEPLOY_DIGEST=driver.subject["digest"],
        XT_DEPLOY_PREVIOUS=driver.previous,
        XT_CANARY_PERCENT=str(config["percent"]),
    )
    with tempfile.TemporaryFile() as sink:
        return int(driver.run(["bash", "-o", "pipefail", "-c", config["shift"]], env, sink))


def canary_mode(percent: int) -> dict[str, str]:
    """Giao ước adapter ở đường canary (SPEC-l4-canary §2.3, D-749): `deploy_E`/`smoke_E`/`digest_E`/`rollback_E` nhận
    `XT_DEPLOY_MODE=canary` và `XT_CANARY_PERCENT` (phần lưu lượng của bản mới); đường thường không có hai biến này."""
    return {"XT_DEPLOY_MODE": "canary", "XT_CANARY_PERCENT": str(percent)}


def _canary_record(core: Core, driver: Any, config: Doc, state: str, reason: str | None) -> Doc:
    now = core.now_iso()
    return {
        "state": state,
        "subject": dict(driver.subject),
        "percent": config["percent"],
        "window_minutes": config["window_minutes"],
        "started": now,
        "decided": None if state == "canary" else now,
        "reason": reason,
        "by": None,
        "thresholds": dict(config["thresholds"]),
    }


def _guard(core: Core, base: Path, config: Doc) -> None:
    """`canary_shift_<E>`/`canary_metrics_<E>` qua guard như lệnh adapter (S-813): bị chặn → 126 trước khi chạy gì."""
    blocked = next((why for why in core.guard_blocks([config["shift"], config["metrics"]], base) if why), "")
    if blocked:
        raise core.DevGuardDenied(blocked)


def _unknown_marker(core: Core, driver: Any, ledger: Doc, slot: Doc, target: Doc | None) -> Callable[[], None]:
    """Trước tác động đầu tiên lên đích: sổ ghi bản đang phục vụ là chưa rõ cho tới khi có kết quả."""

    def mark_unknown() -> None:
        ledger["envs"][driver.environment] = slot
        slot.update(current=None, previous=target, unknown=True)
        core._dev_write(driver.base, ledger)

    return mark_unknown


def _intent_marker(core: Core, driver: Any, ledger: Doc, slot: Doc, receipt: Doc, config: Doc) -> Callable[[], None]:
    """Ngay trước `canary_shift` của `deploy run` (AUD-HAR-1019): sổ ghi canary đang mở kèm biên nhận cài (bản đang phục vụ
    vẫn chưa rõ), để crash sau khi đã đẩy lưu lượng thì `deploy rollback`/`halt` đi đường canary và đưa phần đó về 0."""

    def mark_intent() -> None:
        slot["canary"] = _canary_record(core, driver, config, "canary", None)
        event = {"kind": CANARY_KIND, "env": driver.environment, **slot["canary"]}
        ledger["events"] = keep_events(core, ledger, [{**receipt, "finished": core.now_iso()}, event])
        core._dev_write(driver.base, ledger)

    return mark_intent


def _shift_with_intent(core: Core, driver: Any, config: Doc, mark_intent: Callable[[], None]) -> bool:
    """Kiểm quyền → ghi ý định → `canary_shift`; quyền bị thu hay ghi sổ hỏng thì không đẩy lưu lượng."""
    gate = driver.before_effect

    def gate_then_mark(action: str) -> None:
        gate(action)
        mark_intent()

    driver.before_effect = gate_then_mark
    try:
        return _canary_shift(core, driver, config) == 0
    finally:
        driver.before_effect = gate  # lần lùi sau chỉ kiểm quyền


def _served_marker(core: Core, driver: Any, ledger: Doc, slot: Doc, canary: Doc) -> Callable[[], None]:
    """Sau `canary_shift` 100% đạt: ghi `served_percent` 100 vào canary đang chạy (một lần ghi sổ nguyên tử, AUD-HAR-879)."""

    def mark_served() -> None:
        slot["canary"] = {**canary, "served_percent": 100}
        ledger["envs"][driver.environment] = slot
        core._dev_write(driver.base, ledger)

    return mark_served


def _pinned(ledger: Doc, event: Doc) -> bool:
    """Biên nhận cài và sự kiện mở của canary đang chạy: thăng cấp đọc lại biên nhận đó từ `events` (§2.6)."""
    canary = (ledger["envs"].get(event.get("env")) or {}).get("canary") or {}
    if canary.get("state") not in CANARY_OPEN or event.get("subject") != canary["subject"]:
        return False
    if event.get("kind") == CANARY_KIND:
        return bool(event["started"] == canary["started"])
    return bool(event.get("result") == "deployed")


def keep_events(core: Core, ledger: Doc, new: list[Doc]) -> list[Doc]:
    """`events` nối `new`, giữ 50 mục mới nhất; mục của canary đang chạy bị đẩy ra vẫn giữ ở đầu (§2.6: không bị cắt)."""
    events = [*ledger["events"], *new]
    return [*(event for event in events[:-50] if _pinned(ledger, event)), *events[-50:]]


def run_line(core: Core, base: Path, env: str, receipt: Doc) -> str:
    """Dòng chữ của `deploy run`/`rollback`: lần cài vào canary chưa phải phát hành (AUD-HAR-769, §2.3 bước 4)."""
    canary = (core.read_deploy_ledger(base)["envs"].get(env) or {}).get("canary") or {}
    running = canary.get("state") == "canary" and canary["subject"] == receipt["subject"]
    if running and receipt["result"] == "deployed":  # lùi hỏng khi đang canary in kết quả thật (AUD-HAR-810)
        return (
            f"{env}: canary {canary['percent']}% — chưa thăng cấp, quyết bằng `xt.py deploy canary --env {env}` "
            f"({core.DEPLOY_LEDGER})"
        )
    return f"{env}: {receipt['result']} — {receipt['url']} ({core.DEPLOY_LEDGER})"


def _canary_preconditions(core: Core, driver: Any, slot: Doc, config: Doc) -> None:
    """Trước mọi tác động lên đích: lệnh canary qua guard (S-813) và có bản đang phục vụ đã xác nhận để còn lùi."""
    _guard(core, driver.base, config)
    current = slot["current"]
    if current is None:
        raise core.DeployError(
            f"canary {driver.environment} cần bản đang phục vụ đã xác nhận để quay lui — "
            "chưa có hoặc chưa rõ (`deploy rollback` trước, hoặc lần đầu triển khai không qua canary)"
        )
    if current["subject"]["digest"] == driver.subject["digest"]:
        raise core.DeployError(f"ứng viên trùng bản đang phục vụ {driver.environment} — không có gì để canary")


def canary_run(core: Core, driver: Any, ledger: Doc, slot: Doc, target: Doc | None, receipt: Doc, config: Doc) -> Any:
    """Trình tự canary của `deploy run` (§2.3), thay bước áp dụng; trả (receipt, ok) như `_dev_execute`. Bản mới cài và
    xác nhận như đường cũ (deploy, smoke, digest; hỏng → quay lui), rồi `canary_shift_<E>` lên `canary_percent`; hỏng →
    quay lui. Đạt → `canary.state = canary`, `current` vẫn là bản cũ: chưa thăng cấp (§2.3 bước 4, T-5256 quyết).
    Ý định ghi trước bậc lưu lượng được thay bằng kết quả; lùi hỏng sau bậc đó thì giữ lại (canary còn mở)."""
    _canary_preconditions(core, driver, slot, config)
    current, previous, events_before = slot["current"], slot["previous"], ledger["events"]
    driver.canary_env = canary_mode(config["percent"])
    with driver.workspace():
        driver.before_effect = core._deploy_mutation_gate(
            driver, ledger, _unknown_marker(core, driver, ledger, slot, target)
        )
        installed = core._dev_install(driver, receipt)
        intent = _intent_marker(core, driver, ledger, slot, receipt, config)
        shifted = installed and _shift_with_intent(core, driver, config, intent)
        if installed and not shifted:
            core._dev_restore(driver, receipt, False)
    receipt["finished"] = core.now_iso()
    record = None
    if shifted:
        record = _canary_record(core, driver, config, "canary", None)
    elif installed and receipt["result"] == "rolled_back":  # cài đạt nhưng bậc lưu lượng hỏng: lý do vào sổ canary
        record = _canary_record(core, driver, config, "rolled_back", "shift_failed")
    if receipt["result"] != "rollback_failed":  # bản cũ vẫn (hoặc lại) phục vụ trọn
        slot.update(current=current, previous=previous, unknown=False)
        ledger["events"] = events_before
    if record is not None:
        slot["canary"] = record
    events = [receipt] if record is None else [receipt, {"kind": CANARY_KIND, "env": driver.environment, **record}]
    ledger["events"] = keep_events(core, ledger, events)
    core._dev_write(driver.base, ledger)
    if receipt["result"] == "rollback_failed":
        _block(core, driver)
    return receipt, shifted


def rollback_plan(core: Core, env: str, ledger: Doc, slot: Doc) -> tuple[Doc, list[Doc], Doc, Doc | None]:
    """`deploy rollback --env E`: (bản đang bị thay, artifacts của nó, bản quay về, `previous` sau khi lùi đạt).
    Đang canary hoặc `halt_failed` (🔴 AUD-HAR-800, D-748, S-818; `CANARY_OPEN`): bản quay về là `current` — bản cũ
    vẫn phục vụ phần lớn lưu lượng — hoặc, khi một lần lùi trước hỏng để `current` null, `previous` mà dấu `unknown`
    đã ghi đúng bằng bản đó; không cần
    `previous` có sẵn. Không canary: luật cũ — lùi về `previous`."""
    current, previous = slot["current"], slot["previous"]
    canary = slot.get("canary") or {}
    if canary.get("state") in CANARY_OPEN:
        target = current or previous
        if target is None:
            raise core.DeployError(
                f"{env} đang canary nhưng sổ không còn bản cũ để quay lui (cả `deploy rollback` lẫn `deploy halt` cần bản "
                f"đó) — khôi phục {core.DEPLOY_LEDGER} từ nhánh chính"
            )
        installed = _installed(core, ledger, env, canary)
        return dict(canary["subject"]), installed["artifacts"], target, previous if current else None
    if previous is None:
        raise core.DeployError(f"chưa có bản {env} trước để quay lui")
    source = current or previous
    return source["subject"], source["artifacts"], previous, current


def rollback_events(core: Core, env: str, slot: Doc, receipt: Doc) -> list[Doc]:
    """Sự kiện nối vào `events` sau lần chạy đường thường: quay lui đạt khi đang canary ghi `canary.state = rolled_back`,
    `reason = manual` trong cùng lần ghi sổ (S-818, D-743) để S-810 không chặn lần `deploy run` sau. Lùi hỏng giữ canary
    mở: `deploy rollback` gọi lại được. `by` null: lần lùi tay không ghi người bấm — không chép `by` của lần `halt` hỏng
    trước đó (D-898)."""
    canary = slot.get("canary") or {}
    if receipt["result"] != "rolled_back" or canary.get("state") not in CANARY_OPEN:
        return [receipt]
    record = {**canary, "state": "rolled_back", "decided": receipt["finished"], "reason": "manual", "by": None}
    record.pop("served_percent", None)  # AUD-HAR-876: chỉ có khi đang canary
    slot["canary"] = record
    return [receipt, {"kind": CANARY_KIND, "env": env, **record}]


def rollback_env(core: Core, slot: Doc) -> dict[str, str]:
    """Biến canary cho `deploy rollback` khi đang canary (§2.3, D-749); trống ở đường thường."""
    canary = slot.get("canary") or {}
    # `served_percent`: sau khi `canary_shift` 100% đạt, lưu lượng của bản mới là 100 dù `percent` vẫn là phần cấu hình
    return canary_mode(canary.get("served_percent", canary["percent"])) if canary.get("state") in CANARY_OPEN else {}


def _block(core: Core, driver: Any) -> None:
    reason = f"Triển khai {driver.environment}: quay lui hỏng; chưa xác nhận được bản đang phục vụ."
    core.update_state(
        driver.base,
        lambda cur: {
            **(cur or {"active": True}),
            "blocked": True,
            "blocked_reason": reason,
            "blocked_at": core.now_iso(),
        },
    )


# Cổng SLO (`deploy canary`, §2.4): đọc số đo của bản canary, rồi chờ, giữ (dưới L4), thăng cấp hoặc quay lui.
CANARY_OUTPUT_MAX = 64 * 1024  # byte JSON số đo đọc tối đa; quá → coi như không đọc được
_METRICS_SHAPE = frozenset({"digest", "requests", "errors", "p95_ms", "window"})
_GATE_TEXT = {
    "wait": "chưa đủ cửa sổ quan sát — chưa quyết, sổ không đổi",
    "hold": "số đo đạt — cần người thăng cấp (mức tự chủ dưới L4, SPEC-l4-canary §2.7): nâng `merge_autonomy` lên L4 "
    "rồi gọi lại `xt.py deploy canary --env {env}` trước 2 × cửa sổ, quá hạn thì quay lui `expired` (D-750); sổ không đổi",
}


def _gate_open(core: Core, ledger: Doc, env: str) -> tuple[Doc, Doc]:
    slot = ledger["envs"].get(env) or {}
    canary = slot.get("canary") or {}
    if canary.get("state") != "canary":
        raise core.DeployError(f"{env}: không có canary đang chạy")
    if slot["current"] is None:
        raise core.DeployError(f"{env}: chưa rõ bản đang phục vụ — xử bằng `deploy rollback` trước")
    return slot, canary


def _installed(core: Core, ledger: Doc, env: str, canary: Doc) -> Doc:
    """Biên nhận cài bản canary, đọc từ `events` (luôn giữ khi canary đang chạy — `keep_events`)."""
    for event in reversed(ledger["events"]):
        receipt = event.get("kind") != CANARY_KIND and event["env"] == env and event["result"] == "deployed"
        if receipt and event["subject"] == canary["subject"]:
            return dict(event)
    raise core.DeployError(f"{env}: sổ không còn biên nhận cài bản canary")


def _checked_metrics(core: Core, data: Any, canary: Doc, now: datetime.datetime) -> Doc:
    """JSON của `canary_metrics_<E>` (§2.4): đúng hình (đơn vị khác = khoá khác = sai hình), đúng digest canary, cửa sổ
    nằm trong canary và phủ trọn `window_minutes`, đủ `min_requests`; sai bất kỳ → ValueError (= `unknown`)."""
    if not isinstance(data, dict) or data.keys() != _METRICS_SHAPE or data["digest"] != canary["subject"]["digest"]:
        raise ValueError("hình số đo")
    window = data["window"]
    if not isinstance(window, dict) or window.keys() != {"from", "to"}:
        raise ValueError("cửa sổ")
    low, high = core._deploy_utc(window["from"]), core._deploy_utc(window["to"])
    started = datetime.datetime.fromisoformat(canary["started"])
    if low is None or high is None or not started <= low <= high <= now:
        raise ValueError("cửa sổ")
    if high - low < datetime.timedelta(minutes=canary["window_minutes"]):
        raise ValueError("cửa sổ")
    observed = {key: data[key] for key in CANARY_METRICS}
    if xt_release_ops.field_metrics(observed)["requests"] < canary["thresholds"]["min_requests"]:
        raise ValueError("ít yêu cầu")
    return observed


def _read_metrics(core: Core, driver: Any, command: str, canary: Doc) -> Doc | None:
    """Chạy `canary_metrics_<E>` trong checkout đã duyệt, trần thời gian như lệnh adapter; None = `unknown`."""
    env = core.deploy_command_env(os.environ, driver.env_pass)
    env.update(
        XT_DEPLOY_ENV=driver.environment,
        XT_DEPLOY_STATE=str(driver.state),
        XT_DEPLOY_DIGEST=canary["subject"]["digest"],
    )
    with tempfile.TemporaryFile() as sink:
        rc = int(driver.run(["bash", "-o", "pipefail", "-c", command], env, sink))
        sink.seek(0)
        raw = sink.read(CANARY_OUTPUT_MAX + 1)
    now = datetime.datetime.now(datetime.timezone.utc)  # sau lệnh: cửa sổ in ra không được vượt giờ máy chạy lệnh
    if rc or len(raw) > CANARY_OUTPUT_MAX:
        return None
    try:
        return _checked_metrics(core, json.loads(raw.decode("utf-8")), canary, now)
    except (ValueError, RecursionError):
        return None


def _verdict(core: Core, driver: Any, canary: Doc, config: Doc, elapsed: float) -> tuple[str | None, Doc | None]:
    """Lý do quay lui (None = đạt) và số đo đã kiểm (§2.4, theo thứ tự): quá hạn → `expired`; ngưỡng ở nhánh chính khác
    bản chụp lúc started hoặc khoá hỏng → `unknown_metrics` (S-807); số đo không đọc được → `unknown_metrics`; vượt
    p95 → `slo_p95`; vượt tỉ lệ lỗi → `slo_error`. So với ngưỡng đã chụp, không với giá trị mới."""
    if elapsed > 2 * canary["window_minutes"]:
        return "expired", None
    try:
        settings = _canary_settings(core, driver.environment, config)
    except core.DeployError:
        return "unknown_metrics", None
    if settings["thresholds"] != canary["thresholds"]:
        return "unknown_metrics", None
    _guard(core, driver.base, settings)
    observed = _read_metrics(core, driver, settings["metrics"], canary)
    limits = canary["thresholds"]
    if observed is None:
        return "unknown_metrics", None
    if observed["p95_ms"] > limits["p95_ms"]:
        return "slo_p95", observed
    if 100 * observed["errors"] / observed["requests"] > limits["error_pct"]:
        return "slo_error", observed
    return None, observed


def _promote(core: Core, driver: Any, receipt: Doc, config: Doc, served: Callable[[], None]) -> str | None:
    """Thăng cấp: `canary_shift_<E>` lên 100%, rồi smoke và digest (§2.4 bước 4); hỏng → quay lui, trả lý do."""
    settings = _canary_settings(core, driver.environment, config)
    rc = _canary_shift(core, driver, {**settings, "percent": 100})
    receipt["deploy"] = {"cmd_sha256": hashlib.sha256(settings["shift"].encode()).hexdigest(), "exit_code": rc}
    if rc == 0:
        # AUD-HAR-879: lưu lượng đã ở 100 — ghi sổ trước smoke để `deploy rollback` sau nhận 100 dù bị ngắt;
        # AUD-HAR-893: ghi hỏng (OSError) thì đi tiếp — lần lùi ngay vẫn nhận 100 qua `canary_env`.
        try:
            served()
        except OSError as exc:
            # Cảnh báo chỉ là phụ: stderr hỏng/đóng (OSError, ValueError) không được dừng trước smoke/quay lui.
            with suppress(OSError, ValueError):
                print(f"⚠ không ghi được served_percent vào sổ ({exc}) — đi tiếp smoke/quay lui", file=sys.stderr)
        driver.canary_env = canary_mode(100)
        receipt["smoke"], receipt["served_digest"] = driver.confirm()
        if receipt["served_digest"] == driver.subject["digest"]:
            receipt["result"] = "deployed"
            return None
    core._dev_restore(driver, receipt, False)
    return "smoke_failed" if rc == 0 else "shift_failed"


def _gate_receipt(core: Core, ledger: Doc, run: Doc, config: Doc, current: Doc) -> tuple[Any, Doc]:
    """Driver của adapter cho bản canary (biên nhận cài đọc từ `events`; bản dự phòng là `current` — bản cũ; lệnh từ
    cấu hình nhánh chính) và biên nhận khởi đầu của lần quyết."""
    env = run["env"]
    installed = _installed(core, ledger, env, run["canary"])
    driver = core.DevPreview(
        run["base"],
        run["state"],
        run["timeout"],
        dict(installed["subject"]),
        current["subject"]["digest"],
        approved_head=run["approved"],
        env_pass=core.deploy_env_pass(config),
        canary_env=canary_mode(run["canary"]["percent"]),
    )
    commands = core._deploy_commands(config, env)
    url = core._prepare_configured(
        driver, ledger, current, installed["artifacts"], env, commands, True, config.get(f"url_{env}", "")
    )
    receipt = dev_receipt(core, driver.subject, installed["artifacts"], current["subject"]["digest"])
    receipt.update(env=env, url=url)
    return driver, receipt


def _outcome(env: str, decision: str, state: str, reason: str | None, observed: Doc | None, receipt: Any) -> Doc:
    return {
        "env": env,
        "decision": decision,
        "state": state,
        "reason": reason,
        "metrics": observed,
        "receipt": receipt,
    }


def _gate_record(core: Core, driver: Any, ledger: Doc, run: Doc, receipt: Doc, decided: tuple[str | None, Any]) -> Doc:
    """Ghi sổ sau khi quyết (một lần ghi): thăng cấp → `current` = bản canary, `previous` = bản cũ, `percent` 100;
    quay lui → bản cũ vẫn phục vụ, `rolled_back` kèm lý do; quay lui hỏng → `unknown` + blocked, canary giữ nguyên.
    Số đo đã kiểm chỉ vào sự kiện `kind: canary` (D-742)."""
    reason, observed = decided
    slot, canary = run["slot"], run["canary"]
    old, previous = run["before"]
    receipt["finished"] = core.now_iso()
    result = receipt["result"]
    record: Doc | None = None
    if result == "deployed":
        slot.update(current=receipt, previous=old, unknown=False)
        record = {**canary, "state": "promoted", "percent": 100, "decided": receipt["finished"], "reason": None}
    elif result == "rolled_back":
        slot.update(current=old, previous=previous, unknown=False)
        record = {**canary, "state": "rolled_back", "decided": receipt["finished"], "reason": reason}
    else:
        slot.update(current=None, previous=old, unknown=True)
    events = [receipt]
    if record is not None:
        slot["canary"] = record
        events.append({"kind": CANARY_KIND, "env": driver.environment, **record, **(observed or {})})
    ledger["envs"][driver.environment] = slot
    ledger["events"] = keep_events(core, ledger, events)
    core._dev_write(driver.base, ledger)
    if record is None:
        _block(core, driver)
    decision = "rollback" if run["reason"] else "promote"
    state = str(result if record is None else record["state"])
    return _outcome(driver.environment, decision, state, reason, observed, receipt)


def canary_gate(core: Core, base: Path, state: Path, timeout: int, env: str, config: Doc) -> Doc:
    """Một lần quyết của cổng SLO dưới khoá điều phối. Chưa đủ cửa sổ → `wait` (không cần quyền, không ghi sổ); còn lại
    cần đủ quyền production như `deploy rollback` (cấu hình = nhánh chính, S-808). Dưới L4 số đo đạt → `hold`, không
    tự thăng cấp; đỏ hay `unknown` vẫn quay lui ở mọi mức (S-814, §2.7)."""
    ledger = core.read_deploy_ledger(base)
    slot, canary = _gate_open(core, ledger, env)
    started = datetime.datetime.fromisoformat(canary["started"])
    elapsed = (datetime.datetime.now(datetime.timezone.utc) - started).total_seconds() / 60
    if elapsed < canary["window_minutes"]:
        return _outcome(env, "wait", "canary", None, None, None)
    approved = core._deploy_authorized_head(base, env, config, ledger, core.deploy_env_pass(config))
    old = slot["current"]
    run: Doc = {"base": base, "state": state, "timeout": timeout, "env": env, "approved": approved}
    run.update(slot=slot, canary=canary, before=(old, slot["previous"]))
    driver, receipt = _gate_receipt(core, ledger, run, config, old)
    with driver.workspace():
        reason, observed = _verdict(core, driver, canary, config, elapsed)
        if reason is None and core._autonomy(dict(config))[0] < 4:
            return _outcome(env, "hold", "canary", None, observed, None)
        run["reason"] = reason
        marker = _unknown_marker(core, driver, ledger, slot, old)
        driver.before_effect = core._deploy_mutation_gate(driver, ledger, marker)
        if reason is None:
            reason = _promote(core, driver, receipt, config, _served_marker(core, driver, ledger, slot, canary))
        else:
            core._dev_restore(driver, receipt, True)
    return _gate_record(core, driver, ledger, run, receipt, (reason, observed))


def _gate_line(core: Core, outcome: Doc) -> str:
    text = _GATE_TEXT.get(outcome["decision"], "").format(env=outcome["env"])
    if not text:
        text = outcome["state"] + (f" ({outcome['reason']})" if outcome["reason"] else "") + f" — {core.DEPLOY_LEDGER}"
    return f"{outcome['env']}: {text}"


def cmd_canary(core: Core, args: argparse.Namespace) -> int:
    """`deploy canary --env E [--json]` (§2.2, §2.4): 0 chờ/giữ/thăng cấp · 1 quay lui (kể cả quay lui hỏng) · 2 từ
    chối (không có canary đang chạy, thiếu quyền, sổ hỏng) · 126 guard cấm. Thăng cấp mới ghi sự kiện lát `deployed`."""
    base = core.loop_root(core.project_dir())
    try:
        config = core._xt_keys(base)
        timeout = core._dev_preflight(base, args.env, config)
        with core._dev_lock(base, args.env) as state:
            outcome = canary_gate(core, base, state, timeout, args.env, config)
        receipt = outcome["receipt"]
        if receipt is not None and receipt["result"] == "deployed":
            core._slices().on_deploy(core, base, receipt)
    except (core.DeployError, OSError, ValueError, core._ReleaseTreeError) as exc:
        print(f"✗ deploy canary {args.env}: {exc}", file=sys.stderr)
        return 126 if isinstance(exc, core.DevGuardDenied) else 2
    print(json.dumps(outcome, ensure_ascii=False) if args.json else _gate_line(core, outcome))
    return 0 if receipt is None or receipt["result"] == "deployed" else 1


def halt_actor(core: Core) -> str:
    """`by` của `deploy halt` (§2.5): phiên agent nhận ra được (`agent_session`) là `agent` — `XT_ACTOR=human` không đổi
    được; ngoài phiên, `XT_ACTOR=agent` (pipeline, steward) → `agent`, còn lại `human`. Chỉ là lớp chặn khai nhầm, không
    phải bằng chứng người bấm: agent gỡ được dấu phiên (vd `env -u CLAUDECODE …`, guard cho qua) thì ghi `human`."""
    if core.agent_session() or os.environ.get("XT_ACTOR", "").strip() == "agent":
        return "agent"
    return "human"


def _halt_source(core: Core, base: Path, config: Doc) -> str:
    """Nguồn lệnh adapter của kill switch, cùng nguồn với `deploy rollback`: `xt.yaml` ở cây — và cả `config` đã đọc
    trước khoá, là nguồn lệnh thật — phải trùng bản trên nhánh mặc định của origin (như `remote_authority` và
    `_deploy_authorized_head`, AUD-HAR-757), lệnh chạy trong checkout sạch của HEAD. Không kiểm grant, HEAD trong
    nhánh chính hay sổ trên remote (§2.5). Trả HEAD."""
    text = (base / "xt.yaml").read_text(encoding="utf-8")
    remote = xt_ops_setup.Origin(core, base, load_config=False).file("xt.yaml")
    if remote != text or core._yaml_keys(text) != config:
        raise core.DeployError("cấu hình adapter không khớp nhánh mặc định hiện hành (hoặc không đọc được origin)")
    return core._go_git(base, "không đọc được HEAD", "rev-parse", "--verify", "HEAD").strip()


def _halt_driver(core: Core, run: Doc, config: Doc, ledger: Doc, slot: Doc) -> tuple[Any, Doc, Doc, Doc | None]:
    """Driver và biên nhận của kill switch: bản quay về như `deploy rollback` khi đang canary (`rollback_plan`), lệnh và
    biến của adapter như đường thường; không kiểm quyền production trước tác động (`before_effect` trống)."""
    env = run["env"]
    subject, artifacts, target, after = rollback_plan(core, env, ledger, slot)
    head = _halt_source(core, run["base"], config)
    prior = target["subject"]["digest"]
    env_pass = core.deploy_env_pass(config)
    core.deploy_command_env(os.environ, env_pass)  # thiếu biến đã khai → dừng TRƯỚC khi đụng đích
    driver = core.DevPreview(
        run["base"], run["state"], run["timeout"], dict(subject), prior, approved_head=head, env_pass=env_pass
    )
    driver.canary_env = rollback_env(core, slot)  # `served_percent` khi có, không thì `percent` (§2.6)
    commands = core._deploy_commands(config, env)
    url = core._prepare_configured(driver, ledger, target, artifacts, env, commands, True, config.get(f"url_{env}", ""))
    receipt = dev_receipt(core, dict(subject), artifacts, prior)
    receipt.update(env=env, url=url)
    return driver, receipt, target, after


def canary_halt(core: Core, run: Doc, config: Doc) -> tuple[Doc, Doc]:
    """Kill switch (§2.5, S-811/S-812) dưới khoá điều phối: chỉ khi đang `canary`; `rollback_E` đặt lưu lượng bản mới về
    0 (không `canary_shift_E`, không đọc khoá `canary_*`), rồi smoke/digest xác nhận bản cũ. Đạt → `halted`, bản cũ là
    `current`; hỏng → `halt_failed`, `current` null + `unknown`, blocked. Biên nhận và sự kiện `kind: canary` vào sổ
    trong cùng một lần ghi."""
    env = run["env"]
    ledger = core.read_deploy_ledger(run["base"])
    slot = ledger["envs"].get(env) or {}
    canary = slot.get("canary") or {}
    if canary.get("state") != "canary":
        raise core.DeployError(f"{env}: không có canary đang chạy — không làm gì")
    driver, receipt, target, after = _halt_driver(core, run, config, ledger, slot)
    with driver.workspace():
        _unknown_marker(core, driver, ledger, slot, target)()
        ok = core._dev_restore(driver, receipt, True)
    receipt["finished"] = core.now_iso()
    if ok:
        slot.update(current=target, previous=after, unknown=False)
    state = "halted" if ok else "halt_failed"
    record = {**canary, "state": state, "decided": receipt["finished"], "reason": None, "by": halt_actor(core)}
    record.pop("served_percent", None)  # AUD-HAR-876: chỉ có khi đang canary
    slot["canary"] = record
    ledger["envs"][env] = slot
    ledger["events"] = keep_events(core, ledger, [receipt, {"kind": CANARY_KIND, "env": env, **record}])
    core._dev_write(run["base"], ledger)
    if not ok:
        _block(core, driver)
    return receipt, record


class LockBusy(Exception):
    """Khoá điều phối vẫn bị giữ sau trần chờ của `deploy halt` (§2.2: exit 3, khác "không có canary" exit 2)."""


LOCK_POLL = 0.05  # giây nghỉ giữa hai lần thử khoá điều phối của `deploy halt`


def _wait_lock(core: Core, base: Path, env: str, wait: int) -> tuple[ExitStack, Path]:
    """Giữ khoá điều phối chung mọi env (`_dev_lock`), thử lại tới `wait` giây (trần `XT_DEPLOY_TIMEOUT`): kill switch
    không thua một lệnh deploy đang chạy ở env bất kỳ (D-898). Trả `ExitStack` đang giữ khoá; hết trần → `LockBusy`."""
    deadline = monotonic() + wait
    while True:
        stack = ExitStack()
        try:
            return stack, stack.enter_context(core._dev_lock(base, env))
        except BlockingIOError:
            if monotonic() >= deadline:
                raise LockBusy(
                    f"khoá điều phối đang bận (một lệnh deploy khác giữ khoá) quá {wait} giây — chạy lại `deploy halt`"
                ) from None
            sleep(LOCK_POLL)


def cmd_halt(core: Core, args: argparse.Namespace) -> int:
    """`deploy halt --env E` (§2.5): 0 `halted` · 1 `halt_failed` · 2 từ chối (không có canary đang chạy, adapter thiếu,
    sổ hỏng, `xt.yaml` khác nhánh mặc định) · 3 khoá điều phối bận quá trần · 126 lệnh adapter bị guard cấm. Không cần
    grant hay HEAD ở nhánh chính. Sau `halt_failed` không còn canary đang chạy nên halt lần nữa thoát 2: gỡ bằng
    `deploy rollback` (cần quyền production; lùi theo đường canary về bản cũ mà dấu `unknown` đã ghi — `CANARY_OPEN`).
    Khoá điều phối đang bị giữ → chờ tới `XT_DEPLOY_TIMEOUT` rồi đọc lại sổ dưới khoá (§4); hết trần → exit 3."""
    base = core.loop_root(core.project_dir())
    try:
        config = core._xt_keys(base)
        timeout = core._dev_preflight(base, args.env, config)
        lock, state = _wait_lock(core, base, args.env, timeout)
        with lock:
            run = {"base": base, "state": state, "timeout": timeout, "env": args.env}
            receipt, record = canary_halt(core, run, config)
        core._slices().on_deploy(core, base, receipt)
    except LockBusy as exc:
        print(f"✗ deploy halt {args.env}: {exc}", file=sys.stderr)
        return 3
    except (core.DeployError, OSError, ValueError, core._ReleaseTreeError) as exc:
        print(f"✗ deploy halt {args.env}: {exc}", file=sys.stderr)
        return 126 if isinstance(exc, core.DevGuardDenied) else 2
    served = receipt["served_digest"] or "chưa xác nhận được bản đang phục vụ"
    print(f"{args.env}: {record['state']} (by {record['by']}) — {served} ({core.DEPLOY_LEDGER})")
    return 0 if record["state"] == "halted" else 1
