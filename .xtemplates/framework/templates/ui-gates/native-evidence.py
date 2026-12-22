"""Gắn báo cáo runner và ảnh native vào baseline. Không chạy hoặc tự duyệt bài kiểm.

  build <run.json>      in receipt ra stdout: các trường của `run` kèm SHA-256 của báo cáo và ảnh đặt cạnh run.json
  check <receipt.json>  dựng lại receipt từ mục `run` và hai tệp cạnh receipt, rồi so với receipt đã ghi; bắt buộc
                        `--digest`

Mã thoát: 0 = cấu trúc hợp lệ, tệp khớp băm và `result` khai pass; 1 = như trên nhưng `result` khai fail;
2 = dữ liệu sai, tệp lệch băm, thiếu `--digest` khi check hoặc `--digest` không khớp.

`result` và mọi trường của `run` là lời khai của người chạy: công cụ không đọc báo cáo runner và không phát hiện
được việc sửa các trường đó trong receipt. Chỗ neo toàn vẹn là SHA-256 của chính tệp receipt ghi ở baseline; truyền
nó qua `--digest` khi kiểm lại.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

COMMON = ("target", "os", "build", "commit", "fixture", "task", "result", "report", "image", "runner", "started_at")
MOBILE = ("device", "runtime", "text_size")
DESKTOP = ("window", "scale", "input")
TARGETS: dict[str, tuple[str, ...]] = {
    "ios": MOBILE,
    "android": MOBILE,
    "windows": DESKTOP,
    "macos": DESKTOP,
    "linux": DESKTOP,
}
# Git SHA-1 (40) hoặc SHA-256 (64), chữ thường đầy đủ.
COMMIT = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
STARTED = "%Y-%m-%dT%H:%M:%SZ"


def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    keys = [key for key, _ in pairs]
    if repeated := sorted({key for key in keys if keys.count(key) > 1}):
        raise ValueError(f"Khoá JSON lặp: {repeated}")
    return dict(pairs)


def load(path: Path) -> dict[str, Any]:
    doc = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(doc, dict):
        raise ValueError(f"{path.name} phải là một object JSON")
    return doc


def digest(path: Path) -> str:
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Thiếu tệp bằng chứng hoặc tệp rỗng: {path.name}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fields_of(spec: dict[str, Any]) -> None:
    target = spec["target"]
    fields = {*COMMON, *TARGETS[target]}
    if missing := sorted(fields - spec.keys()):
        raise ValueError(f"Thiếu trường: {missing}")
    if extra := sorted(spec.keys() - fields):
        raise ValueError(f"Trường không thuộc đích {target}: {extra}")
    if blank := sorted(key for key, value in spec.items() if not isinstance(value, str) or not value.strip()):
        raise ValueError(f"Trường phải là chuỗi có nội dung: {blank}")
    if not COMMIT.fullmatch(spec["commit"]):
        raise ValueError("commit phải là SHA đầy đủ, chữ thường")
    if spec["result"] not in ("pass", "fail"):
        raise ValueError("result là pass hoặc fail theo báo cáo của runner")
    if "runtime" in spec and spec["runtime"] not in ("physical", "emulator", "simulator"):
        raise ValueError("runtime là physical, emulator hoặc simulator")
    try:
        datetime.strptime(spec["started_at"], STARTED)
    except ValueError:
        raise ValueError("started_at theo UTC, dạng 2026-12-18T03:04:05Z") from None


def manifest(source: Path, spec: dict[str, Any]) -> dict[str, Any]:
    """Receipt của `spec`, băm hai tệp bằng chứng nằm trong thư mục của `source` (run.json hoặc receipt)."""
    fields_of(spec)
    root = source.parent
    hashes = {}
    for field in ("report", "image"):
        name = Path(spec[field])
        if name.is_absolute() or ".." in name.parts:
            raise ValueError(f"{field} là đường dẫn tương đối trong thư mục hồ sơ")
        path = (root / name).resolve(strict=True)
        if not path.is_relative_to(root):
            raise ValueError(f"{field} trỏ ra ngoài thư mục hồ sơ")
        if path == source:
            raise ValueError(f"{field} không được là chính tệp đang đọc")
        hashes[field] = digest(path)
    if hashes["report"] == hashes["image"]:
        raise ValueError("Báo cáo và ảnh phải là hai tệp khác nội dung")
    return {"schema": 1, "kind": "native-evidence", "run": spec, "sha256": hashes}


def run(args: argparse.Namespace) -> int:
    source = args.file.resolve(strict=True)
    doc = load(source)
    if args.mode == "check" and digest(source) != args.digest:
        raise ValueError("Receipt khác digest đã ghi ở baseline")
    spec = doc if args.mode == "build" else doc.get("run")
    if not isinstance(spec, dict):
        raise ValueError("Receipt thiếu mục run")
    if spec.get("target") != args.target or spec.get("commit") != args.commit:
        raise ValueError("Sai đích hoặc commit")
    result = manifest(source, spec)
    if args.mode == "build":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif doc != result or type(doc["schema"]) is not int:
        raise ValueError("Receipt sai dạng hoặc tệp bằng chứng đã đổi")
    return 0 if spec["result"] == "pass" else 1


SHA256 = re.compile(r"[0-9a-f]{64}")


def normalize_digest(raw: str) -> str:
    """Nhận đúng thứ công cụ hệ điều hành in ra: `sha256sum` (`<hex>  tên-tệp`) và `Get-FileHash` (hex chữ HOA)."""
    parts = raw.split()
    token = parts[0].lower() if parts else ""
    if not SHA256.fullmatch(token):
        raise ValueError("--digest phải là SHA-256: 64 ký tự thập lục phân")
    return token


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["build", "check"])
    parser.add_argument("file", type=Path)
    parser.add_argument("--target", required=True, choices=TARGETS)
    parser.add_argument("--commit", required=True)
    parser.add_argument(
        "--digest", help="SHA-256 của receipt đã ghi ở baseline (bắt buộc với check, không dùng với build)"
    )
    args = parser.parse_args(argv)
    if args.mode == "check" and not args.digest:
        parser.error("check cần --digest: SHA-256 của receipt đã ghi ở baseline")
    if args.digest and args.mode != "check":
        parser.error("--digest chỉ dùng với check")
    try:
        if args.mode == "check":
            args.digest = normalize_digest(args.digest)
        return run(args)
    except (ValueError, OSError, RuntimeError) as error:
        return parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
