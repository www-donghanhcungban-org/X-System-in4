"""Ô CPU dùng chung giữa các tiến trình và phiên trên một máy (T-5338, ADR-0163): mỗi nhân một ô, không daemon.

Mỗi ô là một tệp khoá `flock` trong thư mục tạm riêng người dùng (`<tmp>/xt-slots-<uid>/slot-<i>.lock`); giữ ô = giữ
khoá, nhân hệ điều hành tự nhả khi tiến trình chết (kể cả `kill -9`) nên không có sổ phải dọn. Số ô = số nhân của tiến
trình (`os.process_cpu_count()`, như `nproc`); `XT_SLOTS` hạ trần (nguyên, không vượt số nhân) hoặc `0` = tắt. Ai muốn
ô phải giữ cửa xoay `turn.lock` trong lúc gom ô, nên việc nặng đang gom không bị việc nhẹ chen mãi; hết hạn chờ thì
chạy với số ô đang giữ (có thể 0 — vẫn chạy: không bỏ đói, không làm hook cổng commit hết giờ). Chỉ stdlib; không có
`fcntl` (Windows) hoặc thư mục ô lỗi → không giới hạn (fail-open, như trước T-5338).

Người giữ ô tính cho cả cây tiến trình con của nó (T-5339, ADR-0164): cây con thấy `XT_SLOTS=0` (`nested`) nên không
gom ô lần nữa — lồng nhau thì việc con chờ chính ô tổ tiên đang giữ tới hết hạn. `dev-task.sh` giữ ô cho lệnh nặng qua
`python3 -I xt_slots.py hold N` (tiến trình con giữ ô tới khi ống stdin đóng — bash cha xong hoặc chết)."""

from __future__ import annotations

import os
import sys
import tempfile
import time
import types
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO, Callable, Iterator, List, Mapping, MutableMapping, Optional, Sequence, TextIO

ENV = "XT_SLOTS"
JOBS = "XT_JOBS"  # số tiến trình con lệnh nặng được mở (dev-task.sh, xt.yaml)
WAIT = 300.0  # giây chờ ô tối đa của một việc (hook cổng commit có 1200 s)
POLL = 0.2


def _fcntl() -> Optional[types.ModuleType]:
    """Module `fcntl` hoặc None khi nền tảng không có — như `xt._fcntl`."""
    try:
        import fcntl
    except ImportError:
        return None
    return fcntl


def slot_count(env: Optional[Mapping[str, str]] = None) -> int:
    """Tổng số ô: số nhân; `XT_SLOTS` nguyên ≥ 0 hạ trần (`0` = tắt, vượt số nhân → số nhân); rác → số nhân."""
    cpus = os.process_cpu_count() or 1
    raw = (os.environ if env is None else env).get(ENV, "").strip()
    return min(cpus, int(raw)) if raw.isascii() and raw.isdigit() else cpus


def slot_dir() -> Path:
    """Thư mục ô riêng người dùng (tiền tố `xt-`)."""
    return Path(tempfile.gettempdir()) / f"xt-slots-{os.getuid()}"


class Held:
    """Các ô đang giữ (mỗi ô một fd đã `flock`); `release()` hoặc ra khỏi `with` → đóng fd = nhả khoá."""

    def __init__(self, fds: List[int], total: int) -> None:
        self.fds, self.total = fds, total

    @property
    def count(self) -> int:
        return len(self.fds)

    @property
    def exclusive(self) -> bool:
        """Giữ mọi ô (hoặc ô tắt): không việc nào khác của cơ chế ô giữ ô cùng lúc."""
        return self.count >= self.total

    def release(self) -> None:
        while self.fds:
            os.close(self.fds.pop())

    def __enter__(self) -> Held:
        return self

    def __exit__(self, *exc: object) -> None:
        self.release()


def _try_lock(fc: types.ModuleType, path: Path) -> Optional[int]:
    """fd đã khoá độc quyền không chờ, hoặc None khi đã có người giữ (kể cả fd khác của chính tiến trình này)."""
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fc.flock(fd, fc.LOCK_EX | fc.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    return fd


def _always() -> bool:
    return True


def _gather(
    fc: types.ModuleType, d: Path, want: int, total: int, deadline: float, alive: Callable[[], bool] = _always
) -> List[int]:
    """Giữ cửa xoay rồi gom ô tới `want` hoặc tới hạn (chờ cửa cũng tính vào hạn); nhả cửa xoay khi xong. `alive()` sai
    (bên đặt đã chết — `hold`) → thôi chờ như tới hạn, không giữ cửa xoay cho người không còn."""

    def due() -> bool:
        return time.monotonic() >= deadline or not alive()

    held: List[int] = []
    turn = _try_lock(fc, d / "turn.lock")
    while turn is None and not due():
        time.sleep(POLL)
        turn = _try_lock(fc, d / "turn.lock")
    if turn is None:
        return held
    try:
        while True:
            for i in range(total):
                fd = _try_lock(fc, d / f"slot-{i}.lock") if len(held) < want else None
                held += [] if fd is None else [fd]
            if len(held) >= want or due():
                return held
            time.sleep(POLL)
    except OSError:
        Held(held, total).release()  # không giữ ô mồ côi trong tiến trình sống lâu
        raise
    finally:
        os.close(turn)


def acquire(
    want: int,
    wait: float = WAIT,
    root: Optional[Path] = None,
    total: Optional[int] = None,
    alive: Callable[[], bool] = _always,
) -> Held:
    """Giữ `want` ô (trong [1, tổng ô]) trong tối đa `wait` giây; hết hạn → số ô đã gom (có thể 0). Ô tắt, không có
    `fcntl` hoặc thư mục ô lỗi → `Held` rỗng với tổng 0 (chạy không giới hạn)."""
    n = slot_count() if total is None else total
    fc = _fcntl()
    if n <= 0 or fc is None:
        return Held([], 0)
    d = root or slot_dir()
    try:
        d.mkdir(mode=0o700, exist_ok=True)
        return Held(_gather(fc, d, max(1, min(want, n)), n, time.monotonic() + wait, alive), n)
    except OSError as e:
        print(f"[xt] ô CPU: bỏ giới hạn ({e})", file=sys.stderr)
        return Held([], 0)


@contextmanager
def nested(jobs: Optional[int] = None, env: Optional[MutableMapping[str, str]] = None) -> Iterator[None]:
    """Trong khối: cây tiến trình con không gom ô lần nữa (`XT_SLOTS=0` — người giữ ô đã tính cả cây); `jobs` → đặt
    `XT_JOBS` = số tiến trình lệnh tự song song được mở. Ra khỏi khối → trả hai biến về giá trị cũ (vắng → xoá)."""
    e = os.environ if env is None else env
    saved = {k: e.get(k) for k in (ENV, JOBS)}
    e[ENV] = "0"
    if jobs is not None:
        e[JOBS] = str(jobs)
    try:
        yield
    finally:
        for k, v in saved.items():
            if v is None:
                e.pop(k, None)
            else:
                e[k] = v


def hold(want: int, out: TextIO, stdin: BinaryIO, alive: Optional[Callable[[], bool]] = None) -> int:
    """`xt_slots.py hold N` cho `dev-task.sh` (T-5339): giữ N ô (`0` = mọi ô) trong tối đa `WAIT` giây, in MỘT dòng
    `giữ tổng giây_chờ` rồi giữ tới khi stdin hết (EOF: bash cha đóng ống hoặc chết). Mặc định `alive` = cha còn sống
    (`getppid` không đổi) — cha chết trong lúc chờ thì thôi gom."""
    parent = os.getppid()

    def parent_alive() -> bool:
        return os.getppid() == parent

    t0 = time.monotonic()
    n = slot_count()
    with acquire(want or n, total=n, alive=alive or parent_alive) as held:
        print(f"{held.count} {held.total} {time.monotonic() - t0:.1f}", file=out, flush=True)
        stdin.read()
    return 0


def main(argv: Sequence[str]) -> int:
    """CLI: `hold N` (N nguyên ≥ 0); sai cú pháp → 2; ống hỏng → 1; Ctrl-C → 130 (ô nhả khi tiến trình thoát)."""
    if len(argv) != 2 or argv[0] != "hold" or not (argv[1].isascii() and argv[1].isdigit()):
        print("dùng: xt_slots.py hold N   (N = số ô muốn, 0 = mọi ô)", file=sys.stderr)
        return 2
    try:
        return hold(int(argv[1]), sys.stdout, sys.stdin.buffer)
    except KeyboardInterrupt:
        return 130
    except OSError:
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
