"""Local review coordination only; claims never count as review or merge evidence."""

from __future__ import annotations

import argparse
import json
import re
import time
import uuid
from pathlib import Path
from typing import Any

CLAIMS_FILE = "review-claims.json"
LEASE_SECONDS = 3600
PR_RE = re.compile(r"[1-9][0-9]*")
HEAD_RE = re.compile(r"[0-9a-f]{40}")
ID_RE = re.compile(r"[0-9a-f]{32}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    data: dict[str, Any] = {}
    for key, value in pairs:
        if key in data:
            raise ValueError("duplicate JSON key")
        data[key] = value
    return data


def _load(path: Path) -> dict[str, Any]:
    if path.is_symlink():
        raise OSError(f"{path.name}: symlink")
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    except FileNotFoundError:
        return {}
    except (ValueError, RecursionError) as exc:
        raise OSError(f"{path.name}: invalid JSON") from exc
    if not isinstance(data, dict):
        raise OSError(f"{path.name}: expected object")
    # A write replaces the entire store, so validate every entry, not just the requested PR.
    for key in data:
        if not PR_RE.fullmatch(key):
            raise OSError(f"{path.name}: invalid PR key")
        _entry(data, key)
    return data


def _entry(data: dict[str, Any], key: str) -> dict[str, Any] | None:
    if key not in data:
        return None
    row = data[key]
    if not isinstance(row, dict) or set(row) != {"id", "head", "expires"}:
        raise OSError(f"{CLAIMS_FILE}: invalid claim for PR #{key}")
    if not isinstance(row["id"], str) or not ID_RE.fullmatch(row["id"]):
        raise OSError(f"{CLAIMS_FILE}: invalid id for PR #{key}")
    if not isinstance(row["head"], str) or not HEAD_RE.fullmatch(row["head"]):
        raise OSError(f"{CLAIMS_FILE}: invalid head for PR #{key}")
    if type(row["expires"]) is not int or row["expires"] <= 0:
        raise OSError(f"{CLAIMS_FILE}: invalid expiry for PR #{key}")
    return row


def reserve(core: Any, base: Path, key: str, head: str) -> dict[str, Any]:
    """Serialize a PR in the same local state store, even when its head changes."""
    with core._state_lock(base):
        path = core.state_write_dir(base) / CLAIMS_FILE
        data = _load(path)
        now = int(time.time())
        row = _entry(data, key)
        if row is not None and row["expires"] > now:
            return {"status": "busy", "head": row["head"], "expires": row["expires"]}
        row = {"id": uuid.uuid4().hex, "head": head, "expires": now + LEASE_SECONDS}
        data[key] = row
        core.write_atomic(path, json.dumps(data, indent=2) + "\n")
        return {"status": "acquired", **row}


def release(core: Any, base: Path, key: str, claim_id: str) -> dict[str, Any]:
    """Only the exact claim owner can release; a stale release cannot clear a successor."""
    with core._state_lock(base):
        path = core.state_write_dir(base) / CLAIMS_FILE
        data = _load(path)
        row = _entry(data, key)
        if row is None:
            return {"status": "absent"}
        if row["id"] != claim_id:
            return {"status": "not-owner"}
        del data[key]
        core.write_atomic(path, json.dumps(data, indent=2) + "\n")
        return {"status": "released"}


def claim(core: Any, base: Path, args: argparse.Namespace) -> dict[str, Any]:
    """Reserve first, then evaluate live PR state once. No network call while state.lock is held."""
    result = reserve(core, base, args.pr, args.head)
    if result["status"] != "acquired":
        return result
    keep = False
    try:
        pr = core.load_pr(args)
        d, _, rec = core._pr_next_state(pr, base)
        stale_key = core._sibling_imports("xt_merge_actor").STALE_KEY
        if d.get(stale_key):
            return {"status": "error", "reason": str(d[stale_key])}
        _, out = core._eval_pr_next(pr, d, rec, base)
        if str(out.get("pr")) != args.pr or out.get("head") != args.head:
            return {"status": "stale", "head": out.get("head")}
        if out.get("action") != "review":
            return {"status": "not-required", "action": out.get("action")}
        # The live preflight runs outside state.lock. Recheck the exact lease under
        # the lock before allowing a spawn; expiry alone cannot detect replacement
        # if the wall clock moved backward or the claim was released meanwhile.
        with core._state_lock(base):
            if int(time.time()) >= result["expires"]:
                return {"status": "expired"}
            path = core.state_write_dir(base) / CLAIMS_FILE
            row = _entry(_load(path), args.pr)
            if row != {k: result[k] for k in ("id", "head", "expires")}:
                return {"status": "stale", "reason": "claim-lost"}
            keep = True
        return result
    except core.PrInputError as exc:
        return {"status": "error", "reason": str(exc)}
    finally:
        if not keep:
            release(core, base, args.pr, result["id"])


def add_parsers(sub: Any, core: Any) -> None:
    acquire = sub.add_parser("claim-review", help="reserve a local PR review before launching an AI reviewer")
    acquire.add_argument("--pr", required=True)
    acquire.add_argument("--head", required=True)
    acquire.set_defaults(pr_json=None, fn=lambda args: run(core, args, core.project_dir()))
    drop = sub.add_parser("release-review", help="release your local review claim after review/publish")
    drop.add_argument("--pr", required=True)
    drop.add_argument("--claim-id", required=True)
    drop.set_defaults(fn=lambda args: run(core, args, core.project_dir()))


def run(core: Any, args: argparse.Namespace, base: Path) -> int:
    if not PR_RE.fullmatch(args.pr):
        result = {"status": "error", "reason": "--pr must be a positive decimal PR number"}
    elif args.pr_cmd == "claim-review":
        result = (
            claim(core, base, args)
            if HEAD_RE.fullmatch(args.head)
            else {"status": "error", "reason": "--head must be a full lowercase SHA"}
        )
    else:
        result = (
            release(core, base, args.pr, args.claim_id)
            if ID_RE.fullmatch(args.claim_id)
            else {"status": "error", "reason": "invalid --claim-id"}
        )
    print(json.dumps(result, ensure_ascii=False))
    if result["status"] in ("acquired", "released", "absent"):
        return 0
    return 2 if result["status"] == "error" else 1
