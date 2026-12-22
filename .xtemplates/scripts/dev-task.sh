#!/usr/bin/env bash
# dev-task.sh — điểm vào ỔN ĐỊNH, KHÔNG phụ thuộc stack, cho các tác vụ dev.
#
# Vì sao tồn tại: template hỗ trợ MỌI loại dự án (web/mobile/backend/CLI/data/…),
# nên KHÔNG được hardcode lệnh (npm/ruff/go…) vào hook hay settings. Thay vào đó
# hook chỉ gọi `dev-task.sh <task>`; script này tự phân giải lệnh đúng cho dự án.
#
# Thứ tự phân giải (đầu tiên thắng):
#   1) KHAI BÁO: nếu có xt.yaml (YAML phẳng `task: lệnh`, agent đọc được) hoặc
#      .claude/project-commands.sh (biến bash <task>=lệnh) → chạy lệnh khai báo.
#   2) TỰ DÒ: nhận diện hệ sinh thái (node/python/go/rust/make) → chạy lệnh quy ước. pytest có xdist chạy song song theo
#      số nhân (D-367, D-369): `python3 -P -m pytest -q -n <nhân còn trống>` (`free_jobs`, T-5338; 1 → `pytest -q`),
#      trừ khi cấu hình tắt xdist; XT_JOBS=N chọn số tiến trình (1 = `pytest -q` tuần tự; trần 4×số nhân). unittest giữ
#      `discover` tuần tự.
#   3) NO-OP: không có gì khớp → in thông báo skip, exit 0 (KHÔNG làm gãy dự án nào).
#      Ngoại lệ (ADR-0011): autopilot đang chạy (.autopilot/state.json "active": true) mà `lint`/`test`
#      rỗng hoặc là lệnh không kiểm gì (true, :, exit 0, echo …) → ĐỎ. Cổng rỗng không phải bằng chứng.
#
# Task hỗ trợ: format | lint | typecheck | test | build | critical | gate | gate-par | gate-fast | test-shard |
#   test-combine | test-weights | test-mode | e2e-mode | e2e | require | setup | bootstrap (CPython ≥ 3.13 + công cụ
#   cổng vào .venv)
#   gate = chạy tuần tự build→typecheck→lint→test (cái nào phân giải được), đỏ 1 cái → fail. Cổng đầy đủ = CI (ADR-0056;
#          cục bộ trước cắt bản), `xt.py loop record` dùng đúng lệnh này. Khai `test_floor` → chạy thêm sau `test`;
#          khai `critical` (kiểm thêm theo tệp đổi, T-5423) → chạy cuối. Vắng khoá tuỳ chọn → không chạy, không log skip.
#   critical = chạy khoá `critical` (vắng → skip như typecheck/build). gate-fast KHÔNG chạy nó (cổng commit giữ nhẹ).
#   gate-par = cùng các lệnh của `gate` nhưng chia nhóm độc lập chạy nền CÙNG LÚC (D-128, job `gate` của CI mẫu):
#          typecheck ∥ lint ∥ build → test (→ test_floor). Guard hỏi một lần cho mọi lệnh trước khi chạy nhóm nào; mỗi
#          nhóm log riêng, in lại nguyên khối kèm nhãn nhóm khi xong (theo thứ tự nhóm); đỏ khi nhóm nào đỏ — exit code
#          của nhóm đỏ đầu tiên theo thứ tự đó. Các nhóm không được ghi chung file (vd typecheck sinh mã build đọc) —
#          khi đó dùng `gate`.
#   gate-fast = cổng commit nhanh (`commit_gate: fast` trong xt.yaml): format_check→lint→typecheck→test_fast. test_fast
#          nhận danh sách file đã đổi so với HEAD (staged + chưa staged + file mới chưa ignore) qua biến
#          XT_CHANGED_FILES (mỗi dòng một file); test_fast trống/no-op hoặc không biết file đổi (không phải repo git,
#          chưa có commit) → chạy `test` (không bao giờ yếu hơn test thường). Không chạy build, không ngưỡng coverage
#          riêng — cổng đầy đủ ở CI giữ chúng.
#   test-shard I N [DIR] = chạy phần thứ I (1..N) của bộ test cho CI song song (fan-out): lệnh khai báo `test_list` in
#          mỗi dòng một id test (sắp xếp, bỏ trùng). Có khoá `test_weights` (file JSON {"id": giây}) → chia tham lam
#          LPT theo trọng số (`xt.py test-shard-plan`: nặng trước, vào shard nhẹ nhất; id lạ lấy trung vị; file hỏng →
#          đỏ exit 2, file vắng → mọi id cùng trọng số); không khai → id thứ k (đếm từ 0) thuộc shard (k mod N) + 1.
#          XT_SHARD_FIRST đưa id khớp nguyên dòng lên đầu shard đã chọn, giữ thứ tự của các id còn lại.
#          Mỗi id chạy `test_unit` (id ở "$1") song song theo số nhân còn trống. DIR → export XT_COV_DIR=DIR để `test_unit` ghi
#          dữ liệu coverage vào đó. Đỏ khi `test_list` đỏ, ít hơn XT_MIN_TESTS id (mặc định 1) hoặc shard rỗng.
#   test-weights = đo lại file `test_weights`: chạy `test_unit` lần lượt từng id (coverage vào thư mục tạm), ghi giây
#          (JSON khoá sắp xếp). Chạy tay khi bộ test đổi đáng kể rồi commit file; CI KHÔNG chạy (số đo phụ thuộc máy).
#   test-combine DIR = gộp dữ liệu coverage các shard (fan-in): export XT_COV_DIR=DIR rồi chạy `test_combine` (ngưỡng
#          nằm trong lệnh đó). Không khai `test_list`/`test_unit`/`test_combine` → đỏ (không có no-op cho chia test).
#   require T… = đỏ (exit 1) khi task T phân giải ra rỗng hoặc lệnh không kiểm gì (như `is_noop`), ở mọi pha — bước đầu
#          job `gate` của CI mẫu gọi `require lint test` để `skip` không thành "CI xanh rỗng" (D-096). Trong GitHub
#          Actions in `::error::` nêu khoá cần điền và ví dụ theo stack. typecheck/build rỗng vẫn được (không bắt buộc).
#   setup = cài toolchain/phụ thuộc cho job CI (mẫu `framework/templates/ci.yml`): chạy khoá `setup` (vd `npm ci`). Chỉ
#          lệnh khai báo, không tự dò; vắng/rỗng → log "không khai setup", exit 0; guard cấm lệnh → exit 126.
#   CI mẫu (ADR-0039, ADR-0123 — `gate` · `coverage` · `e2e` · `quality`; mọi lệnh vẫn là khoá của xt.yaml, qua guard):
#   test-mode = in `shard` khi khai đủ lệnh thật `test_list` · `test_unit` · `test_combine`, không thì `whole` (cho CI tự
#          tách test thành job shard + job gộp coverage; mẫu không dùng — ngưỡng coverage nằm trong `test` của `gate`).
#   e2e-mode = in `off` (`e2e` rỗng/no-op), `shard` (lệnh `e2e` dùng $XT_SHARD) hoặc `whole` (chỉ shard 1 chạy cả suite).
#   e2e [I N] = suite E2E: `e2e_setup` (cài trình duyệt…) rồi `e2e` với XT_SHARD="I/N" (mặc định 1/1 — agent chạy tay
#          được); `off` → bỏ qua exit 0; `whole` mà I > 1 → bỏ qua (không chạy trùng cả suite N lần).
#
# Dùng: scripts/dev-task.sh <task>
set -uo pipefail

TASK="${1:-}"
# Gốc dự án: CLAUDE_PROJECT_DIR (hook) > thư mục cha của scripts/ — nhưng khi script nằm ở dự án đích
# (.xtemplates/scripts/dev-task.sh) thì gốc là cha của .xtemplates/, không phải .xtemplates/ (AUD-HAR-001: từng "xanh giả").
_parent="$(cd "$(dirname "$0")/.." && pwd)"
if [ "$(basename "$_parent")" = ".xtemplates" ]; then _parent="$(dirname "$_parent")"; fi
ROOT="${CLAUDE_PROJECT_DIR:-$_parent}"
DECL="$ROOT/.claude/project-commands.sh"
YAML="$ROOT/xt.yaml"
# Runtime riêng cho CLI khung trong CI mẫu. Lệnh của dự án vẫn dùng PATH của dự án.
FRAMEWORK_PYTHON="${XT_FRAMEWORK_PYTHON:-python3}"

log() { printf '[dev-task] %s\n' "$*" >&2; }
HIST_PHASE=""
phase() { # $1=tên pha → nhớ cho sổ lịch sử (cột phase) và ghi vào tệp công cụ đo chỉ định (XT_PHASE_FILE); vắng/lỗi ghi → bỏ qua
  HIST_PHASE="$1"
  [ -z "${XT_PHASE_FILE:-}" ] || printf '%s' "$1" >"$XT_PHASE_FILE" 2>/dev/null || true
}
py_floor_ok() { # $1=trình thông dịch → 0 khi là CPython ≥ 3.13 (ADR-0094)
  "$1" -c 'import sys; raise SystemExit(not (sys.implementation.name == "cpython" and sys.version_info[:2] >= (3, 13)))' 2>/dev/null
}
py_final_ok() { # $1=trình thông dịch → 0 khi là bản chính thức (không alpha/beta/rc)
  "$1" -c 'import sys; raise SystemExit(sys.version_info.releaselevel != "final")' 2>/dev/null
}
python_pin() { # phiên bản ghim trong .python-version: dòng đầu không rỗng/không chú thích, đúng dạng X.Y hoặc X.Y.Z; khác → 3.13
  local v
  v="$(grep -vE '^[[:space:]]*(#|$)' "$ROOT/.python-version" 2>/dev/null | head -n 1 | tr -d '[:space:]')"
  case "$v" in [0-9]*.[0-9]* ) printf '%s' "$v" | grep -qE '^[0-9]+\.[0-9]+(\.[0-9]+)?$' && { printf '%s' "$v"; return; } ;; esac
  printf '3.13'
}

if [ -z "$TASK" ]; then
  log "thiếu tên task. Dùng: dev-task.sh format|lint|typecheck|test|build|critical|gate|gate-fast|gate-par|test-shard|test-combine|test-weights|test-mode|e2e-mode|e2e|require|setup|bootstrap"
  exit 2
fi

# Sổ lịch sử chạy (T-5251, D-710): gate/gate-fast/test/test-weights nối một dòng vào sổ cục bộ (gitignore) khi thoát.
# Fail-open: vắng mô-đun/python hỏng/lỗi ghi đều bỏ qua và không đổi mã thoát; XT_HISTORY=off hoặc ở CI thì không ghi.
HISTORY="$(dirname "$0")/xt_history.py"
history_record() { # $1=mã thoát. `times` chạy ở shell chính (trong $(…) là subshell, ra 0): chuyển hướng ra tệp tạm
  [ -f "$HISTORY" ] || return 0
  local f cpu=""
  if f="$(mktemp 2>/dev/null)"; then
    times >"$f" 2>/dev/null
    cpu="$(sed -n 2p "$f" 2>/dev/null)"
    rm -f "$f"
  fi
  XT_HISTORY_FILE="${XT_HISTORY_FILE:-$ROOT/.xt-history/runs.jsonl}" \
    "$FRAMEWORK_PYTHON" -I "$HISTORY" record --task "$TASK" --exit-code "$1" --start "$HIST_T0" \
    --cpu-times "$cpu" --phase "${HIST_PHASE:-$TASK}" >/dev/null 2>&1 || true
}
case "$TASK" in gate|gate-fast|test|test-weights)
  if [ "${XT_HISTORY:-}" != off ] && [ -z "${CI:-}" ]; then
    HIST_T0="$(date +%s.%N 2>/dev/null || date +%s)"
    trap 'history_record "$?"' EXIT
  fi ;;
esac
# --- 1) Lệnh KHAI BÁO (escape hatch cho mọi dự án đặc thù) --------------------
yaml_has() { [ -f "$YAML" ] && grep -Eq "^$1:" "$YAML"; }
strip_comment() { # bỏ comment YAML: `#` ở đầu giá trị hoặc sau khoảng trắng, ngoài nháy (AUD-HAR-025)
  local s="$1" out="" q="" c prev=" " i
  for ((i = 0; i < ${#s}; i++)); do
    c="${s:i:1}"
    if [ -z "$q" ] && [ "$c" = "#" ] && { [ "$prev" = " " ] || [ "$prev" = $'\t' ]; }; then break; fi
    if [ "$c" = "'" ] || [ "$c" = '"' ]; then
      if [ -z "$q" ]; then q="$c"; elif [ "$q" = "$c" ]; then q=""; fi
    fi
    out+="$c"
    prev="$c"
  done
  printf '%s' "$out"
}
yaml_get() { # giá trị khoá $1 trong xt.yaml; bỏ comment, rồi bỏ nháy chỉ khi cả giá trị là MỘT chuỗi nháy
  # ("a" "b" giữ nguyên; 'it''s' → it's — AUD-CODE-037; giống `yaml_scalar` của xt.py, test so hai bên)
  local v q="'" two="''" dq='^"([^"\\]|\\.)*"$' sq="^'([^']|'')*'\$"
  # khoá trùng: dòng cuối thắng như `_yaml_keys` của xt.py (AUD-XFEAT-002; `doctor` báo lỗi khoá trùng)
  v="$(grep -E "^$1:" "$YAML" | tail -1 | sed -E "s/^$1:[[:space:]]*//")"
  v="$(strip_comment "$v" | sed -E 's/[[:space:]]+$//')"
  if [[ $v =~ $dq ]]; then
    v="${v:1:${#v}-2}"
  elif [[ $v =~ $sq ]]; then
    v="${v:1:${#v}-2}"
    v="${v//$two/$q}"
  fi
  printf '%s\n' "$v"
}
declared_cmd() {
  # In ra lệnh khai báo cho $1 nếu có, ngược lại rỗng. xt.yaml (phẳng) ưu tiên hơn file bash.
  if yaml_has "$1"; then yaml_get "$1"; return 0; fi
  [ -f "$DECL" ] || return 0
  # Nạp trong subshell để không rò biến; lấy giá trị biến trùng tên task.
  # shellcheck source=/dev/null
  ( set +u; . "$DECL" >/dev/null 2>&1; eval "printf '%s' \"\${$1:-}\"" )
}

# --- 2) TỰ DÒ theo hệ sinh thái ---------------------------------------------
node_pm() {
  if   [ -f "$ROOT/pnpm-lock.yaml" ]; then echo "pnpm"
  elif [ -f "$ROOT/yarn.lock" ];      then echo "yarn"
  elif [ -f "$ROOT/bun.lockb" ];      then echo "bun"
  else echo "npm"; fi
}
node_has_script() {
  # $1 = tên script; true nếu package.json khai báo nó.
  [ -f "$ROOT/package.json" ] || return 1
  if command -v jq >/dev/null 2>&1; then
    jq -e --arg s "$1" '.scripts[$s] // empty' "$ROOT/package.json" >/dev/null 2>&1
  else
    grep -Eq "\"$1\"[[:space:]]*:" "$ROOT/package.json"
  fi
}

ncpu() { nproc 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 2; }
free_jobs() { # số tiến trình mặc định (T-5338, D-788) = `free_cores` của xt_verify_pool.py, viết lại bằng bash thuần (rẻ,
  # chạy cả khi không có Python): số nhân trừ số tiến trình đang chạy ở trường 4 `chạy/tổng` của /proc/loadavg (không kể
  # chính tiến trình đọc), trong [1, số nhân]; không đọc được hoặc tệp rác → nửa số nhân, ít nhất 1. $1 = tệp (test).
  local n line="" f=()
  n="$(ncpu)"; [[ "$n" =~ ^[1-9][0-9]{0,5}$ ]] || n=1
  { IFS= read -r line || [ -n "$line" ]; } 2>/dev/null < "${1:-/proc/loadavg}" || line=""
  IFS=$' \t' read -r -a f <<< "$line"
  if [[ "${f[3]:-}" =~ ^([0-9]{1,9})/[0-9]+$ ]]; then
    n=$(( n - (10#${BASH_REMATCH[1]} > 0 ? 10#${BASH_REMATCH[1]} - 1 : 0) ))
  else
    n=$(( n / 2 ))
  fi
  printf '%s' "$(( n < 1 ? 1 : n ))"
}
test_jobs() { # số tiến trình pytest-xdist: XT_JOBS nguyên dương (trần 4×số nhân), rác hoặc không đặt → `free_jobs`;
  # log khi DT_HINT=1
  local j="${XT_JOBS:-}" cap
  cap=$(( $(ncpu) * 4 ))
  if [[ "$j" =~ ^[1-9][0-9]{0,5}$ ]]; then
    if [ "$j" -gt "$cap" ]; then
      [ "${DT_HINT:-}" = 1 ] && log "XT_JOBS=$j vượt trần 4×số nhân — dùng $cap"
      j="$cap"
    fi
    printf '%s' "$j"; return 0
  fi
  if [ -n "$j" ]; then
    [ "${DT_HINT:-}" = 1 ] && log "XT_JOBS='$j' không phải số nguyên dương — dùng mặc định (số nhân còn trống)"
  fi
  free_jobs
}
# Ô CPU dùng chung (T-5339, D-791, ADR-0164): lệnh nặng (`test`, `test_fast`, `test-shard`, mọi lớp test của gate-fast)
# giữ ô của `xt_slots.py` cạnh script này qua tiến trình con `hold` (coproc: ô sống tới khi ống tới nó đóng — xong việc,
# hoặc bash này chết vì bất kỳ lý do gì) rồi chạy với XT_JOBS = số ô giữ (≥ 1) và XT_SLOTS=0 cho cây con (không gom
# lồng). Chờ có hạn (`WAIT` của xt_slots, 300 s, dưới trần 1200 s của hook cổng commit): tới hạn chạy với số ô đang giữ.
# Thiếu Python/mô-đun, bash < 4 (không có coproc), XT_SLOTS=0 hay ô tắt → không đổi gì (chạy như trước, fail-open).
SLOTS_PY="$(dirname "$0")/xt_slots.py"
SLOT_PID="" SLOT_FD="" SLOT_SAVED="" SLOT_SAVED_S=""
slot_want() { # $1=trần (số việc, tuỳ chọn) → số ô muốn: XT_JOBS nguyên dương do người dùng đặt, không thì 0 (mọi ô)
  local w=0
  [[ "${XT_JOBS:-}" =~ ^[1-9][0-9]{0,5}$ ]] && w="$XT_JOBS"
  if [[ "${1:-}" =~ ^[1-9][0-9]{0,8}$ ]] && { [ "$w" -eq 0 ] || [ "$1" -lt "$w" ]; }; then w="$1"; fi
  printf '%s' "$w"
}
slots_take() { # $1=số ô muốn (0 = mọi ô) → giữ ô, export XT_JOBS/XT_SLOTS cho lệnh nặng; không giữ được → không đổi gì
  local held="" total="" waited="" rd="" want
  [ -z "$SLOT_PID" ] || return 0
  [[ "${XT_SLOTS:-}" =~ ^0+$ ]] && return 0 # tắt, hoặc tổ tiên đã giữ ô cho cả cây này
  [ -f "$SLOTS_PY" ] && [ "${BASH_VERSINFO[0]:-0}" -ge 4 ] && command -v "$FRAMEWORK_PYTHON" >/dev/null 2>&1 || return 0
  # eval: bash 3.2 không có từ khoá coproc — đặt thẳng trong hàm thì cả script lỗi cú pháp
  eval 'coproc XT_SLOT { exec "$FRAMEWORK_PYTHON" -I "$SLOTS_PY" hold "$1" 2>/dev/null; }'
  SLOT_PID="${XT_SLOT_PID:-}" rd="${XT_SLOT[0]:-}" SLOT_FD="${XT_SLOT[1]:-}"
  if [ -n "$rd" ] && read -r held total waited <&"$rd" 2>/dev/null && [[ "$held" =~ ^[0-9]+$ && "$total" =~ ^[1-9][0-9]*$ ]]; then
    SLOT_SAVED="${XT_JOBS+1}:${XT_JOBS:-}" # biến cũ (có/vắng) để slots_drop trả lại; XT_SLOTS cũ khác 0 hoặc vắng
    SLOT_SAVED_S="${XT_SLOTS+1}:${XT_SLOTS:-}"
    export XT_JOBS="$((held > 0 ? held : 1))" XT_SLOTS=0
    want="$1"; [ "$want" = 0 ] && want="mọi"
    log "ô CPU: giữ $held/$total ô (muốn $want), chờ ${waited:-?} s → XT_JOBS=$XT_JOBS"
    return 0
  fi
  slots_drop # ô tắt (tổng 0), Python cũ/hỏng → nhả tiến trình con, chạy như trước
}
slot_restore() { # $1=tên biến $2=giá trị lưu `có:giá trị` (có rỗng = vắng)
  if [ "${2%%:*}" = 1 ]; then export "$1=${2#*:}"; else unset "$1"; fi
}
slots_drop() { # nhả ô: đóng ống ghi → tiến trình `hold` đọc tới EOF và thoát (khoá tự nhả); trả XT_JOBS/XT_SLOTS về cũ
  [ -n "$SLOT_PID" ] || return 0
  if [[ "$SLOT_FD" =~ ^[0-9]+$ ]]; then eval "exec $SLOT_FD>&-" 2>/dev/null; fi
  wait "$SLOT_PID" 2>/dev/null
  if [ -n "$SLOT_SAVED" ]; then slot_restore XT_JOBS "$SLOT_SAVED"; slot_restore XT_SLOTS "$SLOT_SAVED_S"; fi
  SLOT_PID="" SLOT_FD="" SLOT_SAVED="" SLOT_SAVED_S=""
}
pytest_xdist_off() { # 0 = tắt xdist có chủ ý: PYTEST_DISABLE_PLUGIN_AUTOLOAD, PYTEST_ADDOPTS hoặc cấu hình pytest ở ROOT có `no:xdist`
  [ -n "${PYTEST_DISABLE_PLUGIN_AUTOLOAD:-}" ] && return 0
  case "${PYTEST_ADDOPTS:-}" in *no:xdist*) return 0 ;; esac
  local f
  for f in pytest.ini .pytest.ini pytest.toml .pytest.toml pyproject.toml tox.ini setup.cfg; do
    [ -f "$ROOT/$f" ] && grep -q 'no:xdist' "$ROOT/$f" 2>/dev/null && return 0
  done
  return 1
}
python_test_cmd() { # lệnh test Python tự dò; DT_HINT=1 (run_task) → log gợi ý/XT_JOBS đúng một lần mỗi lần chạy
  local j rc=0
  if command -v pytest >/dev/null 2>&1; then
    if pytest_xdist_off; then echo "pytest -q"; return 0; fi
    # `python3 -P -m pytest`: đúng interpreter vừa tìm thấy xdist (xdist phụ thuộc pytest) — `pytest` trên PATH có thể
    # là pipx/venv khác không có xdist → `-n` lỗi "unrecognized arguments". `-P` (Python ≥ 3.11): không thêm cwd vào
    # sys.path, như `pytest` — mô-đun ở gốc (`pytest.py`, `_pytest/`, `pluggy.py`, `argparse.py`…) không che pytest
    # (D-371, review #446). Dò xdist cũng với `-P`; python3 < 3.11 không có `-P` (exit 2) → `pytest -q` như trước #444.
    python3 -P -c 'import importlib.util as u,sys; sys.exit(u.find_spec("xdist") is None)' >/dev/null 2>&1 || rc=$?
    if [ "$rc" = 0 ]; then
      j="$(test_jobs)"
      if [ "$j" = 1 ]; then echo "pytest -q"; else echo "python3 -P -m pytest -q -n $j"; fi
      return 0
    fi
    if [ "$rc" = 2 ]; then
      [ "${XT_JOBS:-}" != 1 ] && [ "${DT_HINT:-}" = 1 ] \
        && log "python3 không có '-P' (< 3.11) — chạy 'pytest -q', không '-n' (cần Python ≥ 3.11 để chạy song song)"
      echo "pytest -q"; return 0
    fi
    [ "${XT_JOBS:-}" != 1 ] && [ "${DT_HINT:-}" = 1 ] \
      && log "gợi ý: cài pytest-xdist để chạy test song song theo số nhân (XT_JOBS=1: tuần tự, không gợi ý)"
    echo "pytest -q"; return 0
  fi
  # unittest: `discover` tuần tự như cũ (D-369) — bộ chia theo module tự viết sai với setUpClass/setUpModule skip,
  # load_tests, FunctionTestCase, lớp test định nghĩa ở module khác.
  [ -d "$ROOT/tests" ] && echo "python3 -m unittest discover -s tests"
  return 0
}

detected_cmd() {
  # In ra lệnh tự-dò cho task $1, hoặc rỗng nếu không dò được. Go (`go test` song song theo gói), Rust (`cargo test`
  # song song theo luồng) và Node (jest/vitest dùng worker) đã chạy song song mặc định — giữ nguyên lệnh.
  local t="$1" pm c
  # Node/JS: ưu tiên script cùng tên trong package.json
  if [ -f "$ROOT/package.json" ] && node_has_script "$t"; then
    pm="$(node_pm)"; echo "$pm run $t"; return 0
  fi
  # Python (pyproject.toml)
  if [ -f "$ROOT/pyproject.toml" ]; then
    case "$t" in
      format)    command -v ruff >/dev/null 2>&1 && { echo "ruff format ."; return 0; }
                 command -v black >/dev/null 2>&1 && { echo "black ."; return 0; } ;;
      lint)      command -v ruff >/dev/null 2>&1 && { echo "ruff check ."; return 0; } ;;
      typecheck) command -v pyright >/dev/null 2>&1 && { echo "pyright"; return 0; }
                 command -v mypy >/dev/null 2>&1 && { echo "mypy ."; return 0; } ;;
      test)      c="$(python_test_cmd)"; [ -n "$c" ] && { echo "$c"; return 0; } ;;
    esac
  fi
  # Go
  if [ -f "$ROOT/go.mod" ]; then
    case "$t" in
      format)    echo "gofmt -l -w ."; return 0 ;;
      lint)      echo "go vet ./..."; return 0 ;;
      test)      echo "go test ./..."; return 0 ;;
      build)     echo "go build ./..."; return 0 ;;
    esac
  fi
  # Rust
  if [ -f "$ROOT/Cargo.toml" ]; then
    case "$t" in
      format)    echo "cargo fmt"; return 0 ;;
      lint)      echo "cargo clippy -- -D warnings"; return 0 ;;
      test)      echo "cargo test"; return 0 ;;
      build)     echo "cargo build"; return 0 ;;
    esac
  fi
  # Makefile target trùng tên
  if [ -f "$ROOT/Makefile" ] && grep -Eq "^$t:" "$ROOT/Makefile"; then
    echo "make $t"; return 0
  fi
  return 0
}

resolve() { # $1=task -> in lệnh (khai báo ưu tiên), rỗng nếu không có; khoá "" trong xt.yaml = cố ý bỏ qua
  local c; c="$(declared_cmd "$1")"; { [ -n "$c" ] || yaml_has "$1"; } && { echo "$c"; return 0; }
  detected_cmd "$1"
}

# --- ADR-0011: trong vòng autopilot, lint/test không được là no-op ------------
LOOP_REQUIRED=" lint test "
autopilot_active() { [ -f "$ROOT/.autopilot/state.json" ] && grep -Eq '"active"[[:space:]]*:[[:space:]]*true' "$ROOT/.autopilot/state.json"; }
# Một đoạn no-op (sau khi tách theo `&&` `||` `;`): `true` · `:` · `exit [0]` · `echo|printf` mà đối số không chứa `|`,
# `&`, `;`, backtick, `$(` — `echo go && pytest`, `echo x | sh` là lệnh thật. ĐÚNG chuỗi này ở `xt.py` `GATE_NOOP_SEG`
# (test so hai bên trên cùng bảng ca). Đưa vào awk qua -v (awk tự đổi `\t` thành tab; mawk cũ không có [[:space:]]).
NOOP_RE='true|:|exit( 0)?|(echo|printf)([ \t]([^|&;`$]|[$][^(|&;`$])*)?'
is_noop() { # $1=lệnh -> true nếu rỗng hoặc mọi đoạn nối bằng && ; || đều no-op (`true && :`, `echo a; exit 0`)
  local c; c="$(printf '%s' "$1" | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//')"
  [ -z "$c" ] && return 0
  printf '%s\n' "$c" | awk -v re="^($NOOP_RE)\$" '{
    n = split($0, seg, /&&|\|\||;/)
    for (i = 1; i <= n; i++) {
      s = seg[i]; gsub(/^[ \t]+|[ \t]+$/, "", s)
      if (s != "" && s !~ re) exit 1
    }
  }'
}
loop_noop() { # $1=task $2=lệnh -> true (kèm log) nếu autopilot đang chạy mà task bắt buộc là no-op
  case "$LOOP_REQUIRED" in *" $1 "*) ;; *) return 1 ;; esac
  is_noop "$2" && autopilot_active || return 1
  local why="chưa có lệnh"; [ -n "$2" ] && why="là lệnh không kiểm gì ($2)"
  log "ĐỎ: autopilot đang chạy mà '$1' $why — khai lệnh thật trong xt.yaml (LOOP-HARNESS-008, ADR-0011); cổng rỗng không phải bằng chứng xanh"
}

# Lệnh xt.yaml do model viết được: qua guard của dự án trước khi chạy (LOOP-STOP-027). Không có python3/xt.py cạnh
# script này → chạy như cũ (fail-open về luồng; dự án chưa cài harness).
# XT_FRAMEWORK_PYTHON khai rõ thì phải qua bắt tay: in đúng dấu CPython 3.13 trở lên (ADR-0094). Tên không có
# (`command -v` lỗi) hay chạy được mà không phải CPython ≥ 3.13 (vd `true` exit 0 không in gì) → 126, không bỏ qua guard
# (T-3958).
FW_MARK="xt-cpython-ok"
FW_PROBE='import sys; print("xt-cpython-ok" if sys.implementation.name == "cpython" and sys.version_info[:2] >= (3, 13) else "xt-no")'
FW_READY=""
fw_ready() { # -> 0 hỏi guard được; 1 python3 mặc định vắng (fail-open như cũ); 126 runtime khai rõ không qua bắt tay
  [ -n "$FW_READY" ] && return "$FW_READY"
  if [ -n "${XT_FRAMEWORK_PYTHON:-}" ]; then
    FW_READY=126
    [ "$("$FRAMEWORK_PYTHON" -c "$FW_PROBE" 2>/dev/null)" = "$FW_MARK" ] && FW_READY=0
    [ "$FW_READY" -eq 0 ] ||
      log "$TASK: XT_FRAMEWORK_PYTHON='$FRAMEWORK_PYTHON' không qua bắt tay (cần CPython 3.13 trở lên — ADR-0094) → không chạy lệnh nào"
  else
    FW_READY=1
    command -v "$FRAMEWORK_PYTHON" >/dev/null 2>&1 && FW_READY=0
  fi
  return "$FW_READY"
}
fw_gate() { # $1=xt.py -> 0 hỏi guard; 1 bỏ qua (chưa cài harness/python3 vắng); 126 chặn
  [ -f "$1" ] || return 1
  fw_ready
}
guard_ok() { # $1=lệnh -> 0 nếu được chạy
  local xt; xt="$(dirname "$0")/xt.py"
  fw_gate "$xt"
  case "$?" in 1) return 0 ;; 126) return 1 ;; esac
  # Chỉ exit 126 là chặn: guard cấm lệnh, HOẶC xt.py từ chối runtime không phải CPython ≥ 3.13 (ADR-0094 — chủ đích,
  # không phải fail-open). xt.py sập kiểu khác (exit ≠ 126) → chạy như cũ (fail-open về luồng, ADR-0002).
  CLAUDE_PROJECT_DIR="$ROOT" "$FRAMEWORK_PYTHON" "$xt" guard-check -- "$1"
  [ "$?" -ne 126 ]
}
# gate/gate-fast: hỏi guard MỘT lần cho mọi lệnh của lượt (stdin, các lệnh cách nhau bằng NUL — lệnh nhiều dòng của
# project-commands.sh vẫn nguyên vẹn, review #191; T-1715) thay vì một tiến trình python mỗi lệnh; một lệnh bị cấm → 126,
# không chạy lệnh nào. xt.py in `guard-check: N lệnh` khi đã kiểm → GUARDED_CMDS ghi đúng các lệnh đã hỏi; run_task/
# test_shard chỉ bỏ hỏi lại khi lệnh còn y nguyên (lệnh đổi giữa lượt vẫn qua guard); xt.py cũ (không biết --stdin,
# không in gì) hay sập → hỏi từng lệnh như cũ.
GUARDED_CMDS=""
GSEP=$'\x1f'
guard_cached() { # $1=lệnh -> 0 nếu đúng lệnh này đã qua guard trong lượt
  case "$GUARDED_CMDS" in *"$GSEP$1$GSEP"*) return 0 ;; esac
  return 1
}
guard_ok_all() { # $@=lệnh -> 126 nếu guard cấm lệnh nào, 0 nếu được chạy (ghi GUARDED_CMDS khi xt.py xác nhận)
  local xt n c joined=""; xt="$(dirname "$0")/xt.py"
  fw_gate "$xt"
  case "$?" in 1) return 0 ;; 126) return 126 ;; esac
  n="$(printf '%s\0' "$@" | CLAUDE_PROJECT_DIR="$ROOT" "$FRAMEWORK_PYTHON" "$xt" guard-check --stdin)"
  case "$?" in
    126) return 126 ;;
    0) [ -n "$n" ] && { for c in "$@"; do joined="$joined$GSEP$c$GSEP"; done; GUARDED_CMDS="$joined"; } ;;
  esac
  return 0
}
guard_turn() { # $@=task -> 0 nếu mọi lệnh phân giải được của lượt được chạy; 126 (kèm log) nếu guard cấm/runtime sai
  local t c; local -a cmds=()
  phase guard
  for t in "$@"; do c="$(resolve "$t")"; [ -n "$c" ] && cmds+=("$c"); done
  [ "${#cmds[@]}" -gt 0 ] || return 0
  guard_ok_all "${cmds[@]}" && return 0 # gọi thẳng, không ống: GUARDED_CMDS phải đặt ở shell này, không phải subshell
  # 126 cũng là xt.py từ chối runtime (ADR-0078): kiểm runtime thẳng (không hỏi guard lần hai — T-1715 một lần hỏi
  # mỗi lượt) để log không đổ cho guard (AUD-DOC-296); runtime khai rõ hỏng thì fw_ready đã log
  [ "$FW_READY" = 126 ] && return 126
  if [ "$("$FRAMEWORK_PYTHON" -c "$FW_PROBE" 2>/dev/null)" = "$FW_MARK" ]; then
    log "$TASK: guard cấm một lệnh của xt.yaml → không chạy lệnh nào (LOOP-STOP-027)"
  else
    log "$TASK: xt.py không chạy được bằng '$FRAMEWORK_PYTHON' (exit 126: cần CPython 3.13 trở lên — ADR-0094; đặt XT_FRAMEWORK_PYTHON) → không chạy lệnh nào"
  fi
  return 126
}

# unittest trên Python ≤ 3.11 exit 0 khi KHÔNG test nào chạy (`-k` sai tên, discover sai thư mục) — 3.12+ exit 5. Lệnh
# test exit 0 mà output (stdout hoặc stderr) có dòng tổng kết `Ran 0 tests` → exit 5, cùng chữ ký và cùng mã với
# `zero_tests_red` của xt.py (`loop record`/`verify`), để cổng commit, `gate`, `gate-par`, shard và CI không xanh giả
# khi loop đỏ (AUD-XFEAT-013). pytest tự exit 5, jest exit 1; `go test` "[no tests to run]" exit 0 không bắt (dòng đó
# hợp lệ ở gói không khớp `-run` khi gói khác chạy test).
ZERO_TESTS_RE='^Ran 0 tests\b'
run_counted() { # $@=lệnh như sau `bash -o pipefail -c` → exit của lệnh; 0 mà có `Ran 0 tests` → 5
  local d rc
  d="$(mktemp -d)" || return 2
  { { "$@" | tee -- "$d/out"; } 2>&1 1>&3 3>&- | tee -- "$d/err" >&2; } 3>&1
  rc=$?
  if [ "$rc" -eq 0 ] && grep -Eq "$ZERO_TESTS_RE" -- "$d/out" "$d/err"; then
    log "zero_tests_red: lệnh test exit 0 nhưng in \`Ran 0 tests\` — không test nào chạy, coi là đỏ (exit 5)"
    rc=5
  fi
  rm -rf -- "$d"
  return "$rc"
}

RAN=0
run_task() { # $1=task -> chạy; 0 nếu ok hoặc no-op, khác 0 nếu lệnh fail hoặc no-op trong autopilot
  local cmd rc
  cmd="$(DT_HINT=1 resolve "$1")" # gợi ý của lệnh tự dò in ở lần phân giải này (guard_turn không in)
  if loop_noop "$1" "$cmd"; then return 3; fi
  if [ -z "$cmd" ]; then log "skip: chưa cấu hình/dò được '$1'"; return 0; fi
  RAN=$((RAN + 1))
  phase "$1"
  # Lệnh nặng giữ ô CPU (T-5339); lệnh tự dò (pytest -n) phân giải lại với XT_JOBS = số ô giữ
  case "$1" in test | test_fast) is_noop "$cmd" || { slots_take "$(slot_want)"; [ -z "$SLOT_PID" ] || cmd="$(resolve "$1")"; } ;; esac
  log "run [$1]: $cmd"
  guard_cached "$cmd" || guard_ok "$cmd" || { slots_drop; return 126; }
  # pipefail cho chính lệnh khai báo: `set -o pipefail` ở trên không truyền vào `bash -c` mới, nên
  # `test | tee log` từng xanh giả khi test đỏ.
  case "$1" in
    test | test_fast | test_floor) ( cd "$ROOT" && run_counted bash -o pipefail -c "$cmd" ) ;;
    format) run_format "$cmd" ;;
    *) ( cd "$ROOT" && bash -o pipefail -c "$cmd" ) ;;
  esac
  rc=$?
  slots_drop
  return "$rc"
}

# --- gate-fast: test liên quan file đã đổi ----------------------------------------
changed_files() { # file đổi so với HEAD (theo gốc dự án) + file mới chưa ignore; không phải repo git/chưa có HEAD → 1
  git -C "$ROOT" rev-parse -q --verify HEAD >/dev/null 2>&1 || return 1
  # core.quotePath=false: tên file Unicode (tiếng Việt) ra nguyên văn, không thành "\303\241…" có nháy.
  # --no-renames: đổi tên giữ cả tên cũ để chọn đúng test của file cũ (như pre-bash-guard.sh — review #321).
  # XT_CHANGED_TRACKED_ONLY=1: hook commit đã được guard khẳng định lệnh là `git commit` đứng một mình (T-4013) — tệp
  # chưa track không vào commit nên không tính.
  { git -C "$ROOT" -c core.quotePath=false diff --no-renames --relative --name-only HEAD -- &&
    if [ "${XT_CHANGED_TRACKED_ONLY:-}" != 1 ]; then
      git -C "$ROOT" -c core.quotePath=false ls-files --others --exclude-standard
    fi; } | sort -u
}
fast_test_task() { # in task test cho gate-fast: test_fast nếu có lệnh thật và biết file đổi, ngược lại test
  # XT_GATE_ALL_TESTS=1 (hook commit: diff đụng cấu hình cổng — T-1713): mọi lớp test qua test_list/test_unit, không
  # coverage (`test-all`); dự án chưa khai hai khoá đó → `test` đầy đủ như trước.
  if [ "${XT_GATE_ALL_TESTS:-}" = 1 ]; then
    if yaml_has test_list && yaml_has test_unit; then echo test-all; else echo test; fi
    return 0
  fi
  is_noop "$(resolve test_fast)" && { echo test; return 0; }
  [ -n "${XT_CHANGED_FILES+x}" ] && { echo test_fast; return 0; }
  log "gate-fast: không biết file nào đổi (không phải repo git/chưa có commit) → chạy 'test' đầy đủ"
  echo test
}
gate_report() { # $1=rc $2=tên cổng → log kết quả, exit rc
  if [ "$1" -eq 0 ] && [ "$RAN" -eq 0 ]; then
    log "$2 KHÔNG CHẠY LỆNH NÀO (no-op) — không thấy xt.yaml/lệnh ở $ROOT; đây KHÔNG phải bằng chứng xanh"
  elif [ "$1" -eq 0 ]; then
    log "$2 XANH ($RAN lệnh)"
  fi
  exit "$1"
}

# --- gate-par: nhóm độc lập của `gate` chạy nền cùng lúc (D-128) ------------------------------------------------------
gate_par() { # → exit qua gate_report (rc = exit code nhóm đỏ đầu tiên theo thứ tự nhóm); 126 nếu guard cấm lệnh nào
  local floor="" crit="" d i grc rc=0 ran=0 n; local -a groups=() pids=()
  [ -n "$(declared_cmd test_floor)" ] && floor=" test_floor"
  [ -n "$(declared_cmd critical)" ] && crit=" critical"
  # shellcheck disable=SC2086 # $floor/$crit rỗng hoặc một tên task
  guard_turn build typecheck lint test $floor $crit || exit 126
  groups=("typecheck" "lint" "build test$floor$crit")
  d="$(mktemp -d)" || exit 2
  trap 'kill "${pids[@]}" 2>/dev/null; rm -rf -- "$d"' INT TERM
  for i in "${!groups[@]}"; do
    (
      RAN=0; grc=0
      for t in ${groups[$i]}; do run_task "$t" || { grc=$?; log "nhóm ĐỎ ở '$t' (exit $grc) → dừng nhóm"; break; }; done
      echo "$RAN" > "$d/$i.ran"
      exit "$grc"
    ) > "$d/$i.log" 2>&1 &
    pids+=("$!")
  done
  for i in "${!groups[@]}"; do
    wait "${pids[$i]}"; grc=$?
    log "── nhóm [${groups[$i]// / → }] exit $grc ──"
    cat -- "$d/$i.log" >&2
    n="$(cat -- "$d/$i.ran" 2>/dev/null)"; ran=$((ran + ${n:-0}))
    [ "$grc" -ne 0 ] && [ "$rc" -eq 0 ] && rc=$grc
  done
  trap - INT TERM
  rm -rf -- "$d"
  RAN=$ran
  [ "$rc" -eq 0 ] || log "GATE-PAR ĐỎ (exit $rc của nhóm đỏ đầu tiên)"
  gate_report "$rc" GATE-PAR
}

# --- test-shard / test-combine: chia bộ test cho job CI song song, gộp coverage ----------
shard_jobs() { # số tiến trình của test-shard: XT_JOBS nguyên dương do người dùng đặt, không thì số nhân còn trống
  if [[ "${XT_JOBS:-}" =~ ^[1-9][0-9]{0,5}$ ]]; then printf '%s' "$XT_JOBS"; else free_jobs; fi
}
shard_decl() { # $1=khoá → lệnh khai báo (in ra); thiếu → log, 1
  local c; c="$(declared_cmd "$1")"
  [ -n "$c" ] && ! is_noop "$c" && { printf '%s' "$c"; return 0; }
  log "$TASK: chưa khai lệnh '$1' trong xt.yaml (hoặc là lệnh không kiểm gì) — chia test cần lệnh thật"
  return 1
}
cov_dir() { # $1=thư mục → export XT_COV_DIR (đường dẫn tuyệt đối, tạo nếu chưa có)
  mkdir -p -- "$1" && XT_COV_DIR="$(cd -- "$1" && pwd)" && export XT_COV_DIR
}
xt_py() { # chạy xt.py cạnh script này (cần cho chia theo trọng số); thiếu python3/xt.py → log, 2
  local xt; xt="$(dirname "$0")/xt.py"
  [ -f "$xt" ] && command -v "$FRAMEWORK_PYTHON" >/dev/null 2>&1 || { log "$TASK: cần $FRAMEWORK_PYTHON và $xt (khoá 'test_weights')"; return 2; }
  CLAUDE_PROJECT_DIR="$ROOT" "$FRAMEWORK_PYTHON" "$xt" "$@"
}
weights_file() { # đường dẫn tuyệt đối của `test_weights` trong xt.yaml; rỗng nếu không khai
  local w; w="$(declared_cmd test_weights)"
  case "$w" in "" | /*) printf '%s' "$w" ;; *) printf '%s' "$ROOT/$w" ;; esac
}
shard_pick() { # stdin=id (sắp xếp, bỏ trùng) $1=I $2=N → id của shard I: theo trọng số nếu khai `test_weights`, không thì k mod N
  local w; w="$(weights_file)"
  if [ -z "$w" ]; then awk -v i="$1" -v n="$2" '(NR - 1) % n == i - 1'; return 0; fi
  xt_py test-shard-plan "$1" "$2" --weights "$w"
}
test_shard() { # $1=I (1..N) $2=N [$3=thư mục dữ liệu coverage]
  local i="$1" n="$2" min="${XT_MIN_TESTS:-1}" list unit ids total pick count rc id
  if ! [[ "$i" =~ ^[1-9][0-9]{0,5}$ && "$n" =~ ^[1-9][0-9]{0,5}$ && "$min" =~ ^[0-9]{1,9}$ ]] || [ "$i" -gt "$n" ]; then
    log "test-shard: cần 1 ≤ I ≤ N và XT_MIN_TESTS là số (nhận I='$i' N='$n' XT_MIN_TESTS='$min')"; return 2
  fi
  list="$(shard_decl test_list)" && unit="$(shard_decl test_unit)" || return 2
  unset XT_COV_DIR
  if [ -n "${3:-}" ]; then cov_dir "$3" || return 2; fi
  { guard_cached "$list" && guard_cached "$unit"; } || { guard_ok "$list" && guard_ok "$unit"; } || return 126
  ids="$(cd "$ROOT" && bash -o pipefail -c "$list" | sed 's/\r$//' | grep -v '^[[:space:]]*$' | LC_ALL=C sort -u)" ||
    { log "test-shard: 'test_list' đỏ hoặc không in id nào"; return 1; }
  total="$(printf '%s\n' "$ids" | grep -c .)"
  if [ "$total" -lt "$min" ]; then
    log "test-shard: chỉ có $total id test < XT_MIN_TESTS=$min — liệt kê hỏng thì không được xanh"; return 1
  fi
  pick="$(printf '%s\n' "$ids" | shard_pick "$i" "$n")" || return $?
  [ -n "$pick" ] || { log "test-shard: shard $i/$n rỗng (chỉ $total id) — giảm N"; return 1; }
  if [ -n "${XT_SHARD_FIRST:-}" ]; then
    pick="$(printf '%s\n' "$pick" | awk '
      BEGIN { first = ENVIRON["XT_SHARD_FIRST"] }
      ($0 "") == first { print; next }
      { remaining[++count] = $0 }
      END { for (i = 1; i <= count; i++) print remaining[i] }
    ')" || return $?
  fi
  count="$(printf '%s\n' "$pick" | grep -c .)"
  log "test-shard $i/$n: $count/$total id"
  slots_take "$(slot_want "$count")" # T-5339: không muốn quá số id của shard
  while IFS= read -r id; do printf '%s\0' "$id"; done <<< "$pick" |
    (cd "$ROOT" && run_counted xargs -0 -r -P "$(shard_jobs)" -n 1 bash -o pipefail -c "$unit" _)
  rc=$?
  slots_drop
  return "$rc"
}
test_weights() { # đo lại `test_weights` bằng `test_list` + `test_unit` (coverage vào thư mục tạm, như job `test` của CI)
  local list unit w ids d rc
  w="$(weights_file)"
  [ -n "$w" ] || { log "test-weights: chưa khai 'test_weights' (đường dẫn file trọng số) trong xt.yaml"; return 2; }
  list="$(shard_decl test_list)" && unit="$(shard_decl test_unit)" || return 2
  guard_ok "$list" && guard_ok "$unit" || return 126
  ids="$(cd "$ROOT" && bash -o pipefail -c "$list")" || { log "test-weights: 'test_list' đỏ"; return 1; }
  d="$(mktemp -d)" || return 2
  printf '%s\n' "$ids" | XT_COV_DIR="$d" xt_py test-weights --unit "$unit" --out "$w"
  rc=$?
  rm -rf -- "$d"
  return "$rc"
}
test_combine() { # $1=thư mục chứa dữ liệu coverage của mọi shard
  local c
  [ -n "${1:-}" ] && [ -d "$1" ] || { log "test-combine: cần thư mục dữ liệu có sẵn (nhận '${1:-}')"; return 2; }
  c="$(shard_decl test_combine)" || return 2
  cov_dir "$1" || return 2
  guard_ok "$c" || return 126
  log "test-combine: $c (XT_COV_DIR=$XT_COV_DIR)"
  (cd "$ROOT" && bash -o pipefail -c "$c")
}

# --- require: CI mẫu đỏ khi cổng bắt buộc rỗng (D-096) — `skip` của run_task không được thành "CI xanh rỗng" ----------
require_tasks() { # $@=task → 0 nếu mọi task phân giải ra lệnh thật (khai báo hoặc tự dò), 1 nếu có task rỗng/no-op
  local t c bad=0 msg
  [ "$#" -gt 0 ] || { log "require: cần ít nhất một task (vd: require lint test)"; return 2; }
  for t in "$@"; do
    c="$(resolve "$t")"
    is_noop "$c" || { log "require: '$t' = $c"; continue; }
    bad=1
    msg="xt.yaml chưa khai lệnh thật cho '$t' (đang rỗng hoặc không kiểm gì: '${c}') — CI đỏ tới khi điền khoá '$t:'"
    msg+=" trong xt.yaml (D-096). Ví dụ — Node: lint: npm run lint · test: npm test; Python: lint: ruff check . · test:"
    msg+=" pytest -q; Go: lint: go vet ./... · test: go test ./..."
    if [ "${GITHUB_ACTIONS:-}" = true ]; then printf '::error::%s\n' "$msg"; else log "ĐỎ: $msg"; fi
  done
  return "$bad"
}

# --- CI mẫu (D-115): chế độ test/e2e cho matrix tĩnh — mỗi shard tự quyết, không job lập kế hoạch tuần tự -------------
test_mode() { # in shard|whole — cùng điều kiện với test-shard/test-combine (chỉ lệnh khai báo, không no-op)
  local k c
  for k in test_list test_unit test_combine; do
    c="$(declared_cmd "$k")"
    if [ -z "$c" ] || is_noop "$c"; then echo whole; return 0; fi
  done
  echo shard
}
e2e_mode() { # in off|shard|whole
  local c; c="$(resolve e2e)"
  if is_noop "$c"; then echo off; return 0; fi
  case "$c" in *XT_SHARD*) echo shard ;; *) echo whole ;; esac
}
shard_args_ok() { # $1=I $2=N → 0 nếu 1 ≤ I ≤ N (số)
  [[ "$1" =~ ^[1-9][0-9]{0,5}$ && "$2" =~ ^[1-9][0-9]{0,5}$ ]] && [ "$1" -le "$2" ]
}
e2e_run() { # $1=I $2=N (mặc định 1 1)
  local i="${1:-1}" n="${2:-1}" mode
  shard_args_ok "$i" "$n" || { log "e2e: cần 1 ≤ I ≤ N (nhận I='$i' N='$n')"; return 2; }
  mode="$(e2e_mode)"
  case "$mode" in
    off) log "e2e: chưa khai 'e2e' trong xt.yaml (hoặc là lệnh không kiểm gì) — bỏ qua"; return 0 ;;
    whole)
      if [ "$i" -gt 1 ]; then log "e2e $i/$n: lệnh 'e2e' không dùng \$XT_SHARD — shard 1 chạy cả suite, shard này bỏ qua"; return 0; fi
      n=1 ;;
  esac
  export XT_SHARD="$i/$n"
  guard_turn e2e_setup e2e || return 126
  run_task e2e_setup || return $?
  run_task e2e
}

# --- format-file: format ĐÚNG file vừa sửa (dùng cho auto-format hook) --------
json_ok() { # $1=file → 0 nếu là JSON hợp lệ; không có python3 thì không kiểm được (coi như không hợp lệ: không giữ bản sao)
  command -v python3 >/dev/null 2>&1 && python3 -c 'import json, sys; json.load(open(sys.argv[1], encoding="utf-8"))' "$1" >/dev/null 2>&1
}
# AUD-HAR-422: chỉ bỏ qua thư mục user hiện tại KHÔNG đi xuyên được (thiếu `x`): còn `x` mất `r` (chmod 311) thì formatter
# đi theo chỉ mục git (`git ls-files | xargs …`, `pre-commit run --all-files`) vẫn mở được GO-NO-GO trong đó → dừng.
# $1=stderr của find (LC_ALL=C) → 0 nếu mọi dòng là "Permission denied" trên thư mục có thật thiếu `x`; dòng lạ → 1.
go_skippable() {
  local line p
  [ -s "$1" ] || return 1
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in *"find: "*": Permission denied") ;; *) return 1 ;; esac
    p="${line#*find: }"; p="${p%: Permission denied}" # tên chương trình là argv[0]: `find` hay `/usr/bin/find`
    case "$p" in "'"*"'") p="${p:1:${#p}-2}" ;; esac # GNU bọc nháy đơn, busybox không
    go_untraversable "$p" || return 1
  done <"$1"
}
# $1=đường find báo (tương đối ROOT) → 0 nếu đường đó HOẶC một thư mục tổ tiên (dưới ROOT) có thật và thiếu `x`: thư mục có
# `r` mất `x` (0o600/0o644) vẫn liệt kê được tên con nên find báo `./pgdata/sub`, mà `[ -d ]` không stat được đường đó.
go_untraversable() {
  local p="$1"
  while [ -n "$p" ] && [ "$p" != "." ] && [ "$p" != "/" ]; do
    if [ -d "$ROOT/$p" ] && [ ! -x "$ROOT/$p" ]; then return 0; fi
    case "$p" in */*) p="${p%/*}" ;; *) break ;; esac
  done
  return 1
}
# AUD-SEC-628: formatter khai báo không theo từng file (`prettier --write .`) vẫn chuẩn hoá được dòng §5 → chụp mọi
# `GO-NO-GO*.md` (tên không phân biệt hoa thường) dưới gốc dự án trước khi chạy formatter, khôi phục file nào đổi/mất.
go_snapshot() { # $1=thư mục chụp (rỗng, đã tồn tại)
  local i=0 f rc=0 unx=() skipped=0
  # Thư mục user này không đi xuyên được (thiếu `x`) cắt ngay trong find khi find hỗ trợ `-executable`/`-fprint0` (GNU), danh
  # sách cắt ghi vào "$1/unx" để đếm: tên có dấu/nháy không qua escape của thông báo lỗi (`LC_ALL=C` → `\303\240`) nên không
  # cần khớp tên. find không hỗ trợ → giữ đường cũ (go_skippable): tên lạ không khớp → dừng formatter (fail-closed).
  if ( cd "$ROOT" && find . -maxdepth 0 -executable -fprint0 /dev/null ) >/dev/null 2>&1; then # chỉ xét mã thoát: không cần LC_ALL
    unx=(-type d '!' -executable -prune -fprint0 "$1/unx" -o)
  fi
  # AUD-HAR-399: cả symlink mang tên GO-NO-GO (`GO-NO-GO-v9.md → draft.md`): `cp`/`cmp` đi theo liên kết nên chụp và khôi phục
  # đúng đích; liên kết treo không có gì để chụp → bỏ khỏi danh sách.
  ( cd "$ROOT" || exit 2; LC_ALL=C find . \( -name .git -o -name node_modules -o -name .venv \) -prune -o ${unx[@]+"${unx[@]}"} \( -type f -o -type l \) -iname 'go-no-go*.md' -print0 2>"$1/err" ) >"$1/all" || rc=$?
  # AUD-HAR-417: thư mục không đọc được (dữ liệu docker mode 700 của user khác, chmod 000) — formatter chạy cùng user cũng
  # không đọc được nên bỏ qua; find lỗi khác (hay lỗi không lời) vẫn dừng formatter. LC_ALL=C: thông báo find tiếng Anh.
  if [ "$rc" -ne 0 ]; then
    if ! go_skippable "$1/err"; then cat -- "$1/err" >&2; return 1; fi
    skipped=$(wc -l <"$1/err" | tr -d ' ')
  fi
  if [ -s "$1/unx" ]; then skipped=$((skipped + $(tr -cd '\0' <"$1/unx" | wc -c | tr -d ' '))); fi
  if [ "$skipped" -gt 0 ]; then log "$TASK: bỏ qua $skipped thư mục không đọc được khi tìm GO-NO-GO"; fi
  while IFS= read -r -d '' f; do
    if [ -f "$ROOT/$f" ]; then printf '%s\0' "$f"; fi
  done <"$1/all" >"$1/list"
  while IFS= read -r -d '' f; do
    i=$((i + 1)); cp -p -- "$ROOT/$f" "$1/$i" || return 1
  done <"$1/list"
}
go_restore() { # $1=thư mục chụp
  local i=0 frc=0 f
  while IFS= read -r -d '' f; do
    i=$((i + 1))
    if [ ! -f "$1/$i" ]; then frc=1; continue; fi
    if ! cmp -s -- "$1/$i" "$ROOT/$f" 2>/dev/null; then
      if cp -p -- "$1/$i" "$ROOT/$f"; then
        log "$TASK: formatter đổi GO-NO-GO '$f' (chữ ký §5 là của người) → khôi phục bản trước"
      else
        frc=1
      fi
    fi
  done <"$1/list" || return 1
  return "$frc"
}
run_format() { # $1=lệnh; đối số còn lại được truyền cho bash -c như ở format-file
  local snap rc=0
  snap="$(mktemp -d)" || return 1
  if ! go_snapshot "$snap"; then
    log "$TASK: không sao lưu được GO-NO-GO — dừng formatter"
    rm -rf -- "$snap"
    return 1
  fi
  # AUD-HAR-394: bị ngắt giữa formatter (hook timeout gửi TERM, Ctrl-C) vẫn khôi phục GO-NO-GO và dọn bản chụp
  trap 'go_restore "$snap" || log "$TASK: ngắt — không khôi phục được GO-NO-GO, bản sao ở $snap"; rm -rf -- "$snap"; exit 143' TERM INT HUP
  ( cd "$ROOT" && bash -o pipefail -c "$@" ) || rc=$?
  trap - TERM INT HUP
  if ! go_restore "$snap"; then
    log "$TASK: không khôi phục được GO-NO-GO — giữ bản sao ở '$snap'"
    return 1
  fi
  rm -rf -- "$snap"
  [ "$TASK" = format-file ] && return 0  # formatter của hook là best-effort; lỗi bảo vệ vẫn trả đỏ
  return "$rc"
}
real_path() { # $1=đường dẫn (tương đối theo gốc dự án như lúc formatter chạy) → đường dẫn thật; thiếu realpath thì dùng python3
  if command -v realpath >/dev/null 2>&1; then ( cd "$ROOT" && realpath -- "$1" ) 2>/dev/null && return 0; fi
  command -v python3 >/dev/null 2>&1 && ( cd "$ROOT" && python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$1" ) 2>/dev/null
  return 0
}
declared_format_file() {
  if yaml_has format_file; then yaml_get format_file; return 0; fi
  [ -f "$DECL" ] || return 0
  # shellcheck source=/dev/null
  ( set +u; . "$DECL" >/dev/null 2>&1; eval "printf '%s' \"\${format_file:-}\"" )
}
resolve_format_file() { # $1=path -> in lệnh format 1 file (file là "$1" khi chạy), rỗng nếu không có
  local p="$1" tmpl ext
  tmpl="$(declared_format_file)"
  if [ -n "$tmpl" ]; then tmpl="${tmpl//\"\{\}\"/\"\$1\"}"; printf '%s' "${tmpl//\{\}/\"\$1\"}"; return 0; fi
  ext="${p##*.}"
  case "$ext" in
    js|jsx|ts|tsx|mjs|cjs|json|css|scss|md|mdx|html|yaml|yml)
      if command -v npx >/dev/null 2>&1 && [ -f "$ROOT/package.json" ]; then
        echo 'npx --no-install prettier --write "$1"'; return 0; fi ;;
    py)
      command -v ruff  >/dev/null 2>&1 && { echo 'ruff format "$1"'; return 0; }
      command -v black >/dev/null 2>&1 && { echo 'black "$1"';       return 0; } ;;
    go)  command -v gofmt   >/dev/null 2>&1 && { echo 'gofmt -w "$1"'; return 0; } ;;
    rs)  command -v rustfmt >/dev/null 2>&1 && { echo 'rustfmt "$1"';  return 0; } ;;
  esac
  return 0
}

# --- Điều phối ---------------------------------------------------------------
case "$TASK" in
  format|lint|typecheck|test|build|critical)
    run_task "$TASK"; exit $? ;;
  format-file)
    P="${2:-}"; [ -n "$P" ] || { log "format-file: thiếu path"; exit 0; }
    # Dòng ký §5 của `GO-NO-GO*.md` là của người (AUD-SEC-628): formatter chuẩn hoá dòng guard đã cho qua thành dòng ký
    # hợp lệ — không chạm file này, tên hay đích symlink (so tên chữ thường như guard `GO_NO_GO_NAME`).
    for N in "$P" "$(real_path "$P")"; do
      case "$(basename -- "${N:-.}" | tr '[:upper:]' '[:lower:]')" in
        go-no-go*.md) log "skip format-file: GO-NO-GO*.md do người ký, formatter không chạm ('$P')"; exit 0 ;;
      esac
    done
    C="$(resolve_format_file "$P")"
    [ -n "$C" ] || { log "skip format-file: không có per-file formatter cho '$P'"; exit 0; }
    log "format-file: $C  (\$1=$P)"
    # Formatter khai báo cho ngôn ngữ khác (vd `ruff format {}` với file .json) có thể làm hỏng JSON — file JSON đang
    # hợp lệ mà sau format không còn hợp lệ thì khôi phục bản trước (AUD-HAR-037).
    F="$P"; case "$F" in /*) ;; *) F="$ROOT/$F" ;; esac
    keep=""
    case "$F" in
      *.json | *.JSON) json_ok "$F" && keep="$(mktemp)" && { cp -p -- "$F" "$keep" || { rm -f -- "$keep"; keep=""; }; } ;;
    esac
    # Lệnh `format_file` khai báo (xt.yaml/project-commands — người hay agent viết được) qua guard như mọi lệnh khai
    # báo (LOOP-STOP-027); mẫu dựng sẵn của khung (prettier/ruff/black/gofmt/rustfmt với "$1") là hằng trong file này
    # nên không khởi động guard (−260–370 ms mỗi lần Edit/Write; PLAN-3.12 T-1712).
    if [ -n "$(declared_format_file)" ]; then
      guard_ok "$C" || exit 0 # format_file bị guard cấm: không format, không chặn lượt sửa (PostToolUse)
    else
      log "format-file: mẫu dựng sẵn của khung — không qua guard"
    fi
    format_rc=0
    run_format "$C" _ "$P" || format_rc=$?
    if [ -n "$keep" ]; then
      json_ok "$F" || { cp -p -- "$keep" "$F"; log "format-file: formatter làm hỏng JSON '$P' → khôi phục bản trước"; }
      rm -f -- "$keep"
    fi
    exit "$format_rc" ;;
  gate)
    rc=0
    # test_floor (T-1812): khoá có lệnh → chạy sau `test` (vd kiểm sàn runtime của dự án); vắng/rỗng → không chạy.
    FLOOR=""; [ -n "$(declared_cmd test_floor)" ] && FLOOR=test_floor
    # critical (T-5423): kiểm thêm theo tệp đổi, chạy cuối; vắng khoá → không chạy (dự án đích không phải khai).
    CRIT=""; [ -n "$(declared_cmd critical)" ] && CRIT=critical
    guard_turn build typecheck lint test $FLOOR $CRIT || exit 126
    for t in build typecheck lint test $FLOOR $CRIT; do
      run_task "$t" || { rc=1; log "GATE ĐỎ ở '$t' → dừng"; break; }
    done
    gate_report "$rc" GATE ;;
  gate-par)
    gate_par ;;
  gate-fast)
    rc=0
    if CHANGED="$(changed_files)"; then export XT_CHANGED_FILES="$CHANGED"; else unset XT_CHANGED_FILES; fi
    unset XT_CHANGED_TRACKED_ONLY # chỉ để tính tập tệp đổi; không rò vào lệnh test con (test của chính dev-task.sh)
    FT="$(fast_test_task)"
    if [ "$FT" = test-all ]; then guard_turn format_check lint typecheck test_list test_unit
    else guard_turn format_check lint typecheck "$FT"; fi || exit 126
    for t in format_check lint typecheck "$FT"; do
      if [ "$t" = test-all ]; then
        RAN=$((RAN + 1)); phase test-all; log "run [test-all]: mọi lớp test qua test_list/test_unit, không coverage (XT_GATE_ALL_TESTS=1)"
        ( unset XT_GATE_ALL_TESTS; test_shard 1 1 ) # không rò cờ vào test con: test của chính gate-fast đọc cờ này
      else
        run_task "$t"
      fi || { rc=1; log "GATE-FAST ĐỎ ở '$t' → dừng"; break; }
    done
    gate_report "$rc" GATE-FAST ;;
  test-shard)
    test_shard "${2:-}" "${3:-}" "${4:-}"; exit $? ;;
  test-combine)
    test_combine "${2:-}"; exit $? ;;
  test-weights)
    test_weights; exit $? ;;
  test-mode)
    test_mode; exit $? ;;
  e2e-mode)
    e2e_mode; exit $? ;;
  e2e)
    e2e_run "${2:-1}" "${3:-1}"; exit $? ;;
  require)
    shift; require_tasks "$@"; exit $? ;;
  bootstrap)
    # Mốc 1/3 — cài khung (T-4011): CPython ≥ 3.13 (ADR-0094) + công cụ cổng trong `.venv`. Mốc 2 (chạy ứng dụng) là
    # `setup` của dự án, mốc 3 (đủ điều kiện production) là release-check/G7 — bootstrap không chạm hai mốc đó. Đã kiểm:
    # Linux (Ubuntu của CI và container cloud); hệ điều hành khác chưa kiểm.
    PY="${XT_PYTHON:-python3}"
    if ! py_floor_ok "$PY" || ! py_final_ok "$PY"; then
      if command -v uv >/dev/null 2>&1; then
        WANT="$(python_pin)"
        log "run [bootstrap]: uv python install $WANT"
        uv python install "$WANT" || exit $?
        PY="$(uv python find "$WANT")" || exit $?
        py_floor_ok "$PY" || { log "bootstrap: uv trả '$PY' nhưng không đạt CPython ≥ 3.13"; exit 3; }
        py_final_ok "$PY" || log "bootstrap: '$PY' vẫn là bản tiền phát hành — ghim $WANT trong .python-version là bản chính thức?"
      elif ! py_floor_ok "$PY"; then
        log "bootstrap: cần CPython ≥ 3.13 (hiện: $("$PY" -V 2>&1 || echo "không chạy được $PY")) — cài bằng gói hệ điều hành hoặc uv rồi chạy lại"
        exit 3
      else
        log "bootstrap: $("$PY" -V 2>&1) là bản tiền phát hành và máy không có uv để lấy bản chính thức — cổng cục bộ có thể lệch CI; tiếp tục với bản này"
      fi
    fi
    VENV="$ROOT/.venv"
    if [ ! -x "$VENV/bin/python3" ]; then
      log "run [bootstrap]: $PY -m venv .venv"
      "$PY" -m venv "$VENV" || exit $?
    fi
    py_floor_ok "$VENV/bin/python3" || {
      log "bootstrap: .venv dùng Python dưới sàn CPython 3.13 ($("$VENV/bin/python3" -V 2>&1)) — xoá .venv rồi chạy lại để dựng bằng $PY"
      exit 3
    }
    if [ -f "$ROOT/requirements-dev.txt" ]; then
      log "run [bootstrap]: pip install --require-hashes -r requirements-dev.txt"
      "$VENV/bin/python3" -m pip install --quiet --require-hashes -r "$ROOT/requirements-dev.txt" || exit $?
    fi
    log "bootstrap xong — đặt .venv đầu PATH để hook (python3 -I) thấy công cụ cổng: export PATH=\"$VENV/bin:\$PATH\""
    exit 0 ;;
  setup)
    C="$(declared_cmd setup)"
    [ -n "$C" ] || { log "setup: không khai setup trong xt.yaml — bỏ qua (dùng toolchain sẵn có của máy)"; exit 0; }
    log "run [setup]: $C"
    guard_ok "$C" || exit 126
    ( cd "$ROOT" && bash -o pipefail -c "$C" ); exit $? ;;
  *)
    log "task không hợp lệ: '$TASK' (format|lint|typecheck|test|build|critical|gate|gate-fast|gate-par|test-shard|test-combine|test-weights|test-mode|e2e-mode|e2e|require|setup|bootstrap)"; exit 2 ;;
esac
