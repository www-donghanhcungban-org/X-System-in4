#!/usr/bin/env bash
# xt-perm-setup.sh — script cài quyền L4 do CHỦ chạy (SPEC-perm-check §3.3, D-754, ADR-0171).
#
#   scripts/xt-perm-setup.sh            in kế hoạch (như --dry-run): từng bước và giá trị hiện tại, không đổi gì
#   scripts/xt-perm-setup.sh --apply    làm từng bước; trước mỗi thay đổi ghi giá trị cũ vào docs/ops/perm-setup-<ngày>.json
#
# Phạm vi: cấu hình GitHub của repo thuộc tổ chức (scope token gh, ruleset nhánh chính, tên secret XT_STEWARD_TOKEN).
# Không bao giờ ghi ~/.claude/, managed settings hay autoMode: phần đó chỉ in mẫu cho chủ tự dán.
# Thiếu gh, thiếu quyền admin, thiếu secret → dừng đúng bước đó, in lý do, làm tiếp bước độc lập. Idempotent.
set -u

RULESET_FILE=".github/rulesets/main.json"
SECRET_NAME="XT_STEWARD_TOKEN"
mode="plan"
slug=""
admin="no"
backup=""
entries=()

usage() {
  sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
}

say() {
  printf '%s\n' "$*"
}

step() {
  printf '\n== %s\n' "$*"
}

# Ghi giá trị cũ (JSON) của một bước vào tệp đường lùi TRƯỚC khi đổi; không bao giờ ghi giá trị secret.
record() {
  local name="$1" old="$2" day n
  if [ -z "$backup" ]; then
    day="$(date -u +%Y-%m-%d)"
    if [ -L docs ] || [ -L docs/ops ]; then
      say "  dừng: docs hoặc docs/ops là symlink — không ghi tệp đường lùi xuyên symlink"
      return 1
    fi
    mkdir -p docs/ops || return 1
    backup="docs/ops/perm-setup-$day.json"
    n=2
    while [ -e "$backup" ] || [ -L "$backup" ]; do
      backup="docs/ops/perm-setup-$day-$n.json"
      n=$((n + 1))
    done
  fi
  # Mỗi lần ghi lại cả tệp: kiểm lại symlink ngay trước khi ghi (`>` đi xuyên symlink, kể cả symlink treo).
  if [ -L "$backup" ]; then
    say "  dừng: $backup là symlink — không ghi xuyên symlink"
    return 1
  fi
  entries+=("{\"step\": \"$name\", \"at\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\", \"old\": $old}")
  local IFS=","
  printf '[%s]\n' "${entries[*]}" >"$backup" || return 1
  say "  đã ghi giá trị cũ vào $backup"
}

check_repo() {
  step "Repo"
  local owned perm
  slug="$(gh repo view --json nameWithOwner --jq .nameWithOwner 2>/dev/null)" || slug=""
  if [ -z "$slug" ]; then
    say "  không xác định được repo (gh repo view lỗi): bỏ các bước ruleset và secret"
    return 1
  fi
  owned="$(gh repo view --json isInOrganization --jq .isInOrganization 2>/dev/null)" || owned=""
  perm="$(gh repo view --json viewerPermission --jq .viewerPermission 2>/dev/null)" || perm=""
  say "  $slug · thuộc tổ chức: ${owned:-?} · quyền của bạn: ${perm:-?}"
  if [ "$owned" != "true" ]; then
    say "  repo không thuộc tổ chức: script không đổi cấu hình repo ngoài tổ chức, bỏ các bước ruleset và secret"
    slug=""
    return 1
  fi
  if [ "$perm" = "ADMIN" ]; then
    admin="yes"
  else
    say "  thiếu quyền admin: các bước ruleset và secret chỉ in, không làm"
  fi
  return 0
}

step_scopes() {
  step "Scope token gh (repo, workflow)"
  local scopes
  scopes="$(gh auth status --active --json hosts --jq '.hosts[][] | select(.active) | .scopes' 2>/dev/null)" || scopes=""
  say "  scope hiện tại: ${scopes:-không đọc được}"
  local list=",${scopes// /},"
  if [[ $list == *,repo,* && $list == *,workflow,* ]]; then
    say "  đủ, không cần làm gì"
    return 0
  fi
  say "  sẽ chạy: gh auth refresh -s repo,workflow"
  [ "$mode" = "apply" ] || return 0
  record "gh-scopes" "\"${scopes//\"/}\"" || return 1
  gh auth refresh -s repo,workflow
}

ruleset_name() {
  python3 -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["name"])' "$RULESET_FILE"
}

step_ruleset() {
  step "Ruleset nhánh chính ($RULESET_FILE)"
  local name id="" rid rname old
  if [ ! -f "$RULESET_FILE" ]; then
    say "  không có $RULESET_FILE: bỏ bước này"
    return 1
  fi
  name="$(ruleset_name 2>/dev/null)" || name=""
  if [ -z "$name" ]; then
    say "  $RULESET_FILE không có khoá name: bỏ bước này"
    return 1
  fi
  # Chỉ ruleset của chính repo (ruleset tổ chức trùng tên không được PUT ở đây); đủ mọi trang.
  local jq='.[] | select(.source_type == "Repository") | [.id, .name] | @tsv'
  if ! gh api --paginate "repos/$slug/rulesets" --jq "$jq" >"$work/rulesets.tsv" 2>/dev/null; then
    say "  không đọc được danh sách ruleset của $slug: bỏ bước này"
    return 1
  fi
  while IFS=$'\t' read -r rid rname; do
    if [ "$rname" = "$name" ]; then
      id="$rid"
    fi
  done <"$work/rulesets.tsv"
  if [ -n "$id" ]; then
    say "  ruleset hiện tại: id $id ($name)"
    say "  sẽ chạy: gh api --method PUT repos/$slug/rulesets/$id --input $RULESET_FILE"
  else
    say "  chưa có ruleset tên \"$name\""
    say "  sẽ chạy: gh api --method POST repos/$slug/rulesets --input $RULESET_FILE"
  fi
  [ "$mode" = "apply" ] || return 0
  if [ "$admin" != "yes" ]; then
    say "  dừng: cần quyền admin trên $slug"
    return 1
  fi
  if [ -z "$id" ]; then
    record "ruleset" "null" || return 1
    gh api --method POST "repos/$slug/rulesets" --input "$RULESET_FILE" >/dev/null
    return
  fi
  if ! gh api "repos/$slug/rulesets/$id" >"$work/ruleset-old.json" 2>/dev/null; then
    say "  dừng: không đọc được ruleset $id để ghi giá trị cũ"
    return 1
  fi
  old="$(cat "$work/ruleset-old.json")"
  record "ruleset" "$old" || return 1
  gh api --method PUT "repos/$slug/rulesets/$id" --input "$RULESET_FILE" >/dev/null
}

merge_actor() {
  local line
  line="$(grep -E '^merge_actor:' xt.yaml 2>/dev/null | tail -1)"
  line="${line#merge_actor:}"
  line="${line%%#*}"
  line="${line//[\"\' ]/}"
  printf '%s\n' "${line:-steward}"
}

step_secret() {
  step "Secret $SECRET_NAME (merge_actor: steward)"
  local actor found
  actor="$(merge_actor)"
  if [ "$actor" != "steward" ]; then
    say "  merge_actor: $actor — không cần $SECRET_NAME"
    return 0
  fi
  if ! gh secret list --repo "$slug" --json name --jq '.[].name' >"$work/secrets.txt" 2>/dev/null; then
    say "  không đọc được danh sách secret (cần quyền admin): bỏ bước này"
    return 1
  fi
  found="no"
  if grep -qx "$SECRET_NAME" "$work/secrets.txt"; then
    found="yes"
  fi
  say "  có $SECRET_NAME: $found (chỉ đọc tên, không đọc giá trị)"
  if [ "$found" = "yes" ]; then
    say "  đủ, không cần làm gì"
    return 0
  fi
  say "  sẽ chạy: gh secret set $SECRET_NAME --repo $slug (giá trị lấy từ biến môi trường $SECRET_NAME hoặc nhập tay)"
  [ "$mode" = "apply" ] || return 0
  if [ "$admin" != "yes" ]; then
    say "  dừng: cần quyền admin trên $slug"
    return 1
  fi
  if [ -z "${XT_STEWARD_TOKEN:-}" ] && ! [ -t 0 ]; then
    # Không TTY thì `gh secret set` đọc stdin (có thể rỗng) và đặt secret rỗng.
    say "  dừng: cần biến môi trường $SECRET_NAME hoặc chạy ở terminal (TTY) để nhập tay"
    return 1
  fi
  record "secret" "{\"name\": \"$SECRET_NAME\", \"present\": false}" || return 1
  if [ -n "${XT_STEWARD_TOKEN:-}" ]; then
    printf '%s' "$XT_STEWARD_TOKEN" | gh secret set "$SECRET_NAME" --repo "$slug"
  else
    gh secret set "$SECRET_NAME" --repo "$slug"
  fi
}

print_automode_sample() {
  step "Bộ phân loại Auto (PC-07, PC-09): chỉ in mẫu, script không ghi ~/.claude/"
  say "  Chủ tự mở ~/.claude/settings.json và dán (giữ \$defaults; mỗi mục là câu mô tả sự thật, RUNBOOK-AUTO-MODE §3):"
  cat <<'EOF'
  "autoMode": {
    "environment": [
      "$defaults",
      "Tổ chức GitHub <điền tên tổ chức> sở hữu repo <điền owner/repo>.",
      "Môi trường production <điền tên> và dữ liệu người dùng thật nằm ở <điền vị trí>.",
      "Máy chạy phiên là <điền: máy dev cá nhân / VM dùng một lần / container cloud>."
    ]
  }
  Lần bị chặn gần đây: /permissions → Recently blocked; cấu hình hiệu lực: claude auto-mode config.
EOF
}

if [ "$#" -gt 1 ]; then
  say "thừa đối số: ${*:2} (chỉ một cờ: --dry-run hoặc --apply)" >&2
  exit 2
fi
case "${1:-}" in
  "" | --dry-run) mode="plan" ;;
  --apply) mode="apply" ;;
  -h | --help)
    usage
    exit 0
    ;;
  *)
    say "cờ lạ: $1 (dùng --dry-run hoặc --apply)" >&2
    exit 2
    ;;
esac

root="$(git rev-parse --show-toplevel 2>/dev/null)" || root=""
if [ -z "$root" ]; then
  say "chạy trong repo git (gốc dự án)" >&2
  exit 2
fi
cd "$root" || exit 2
work="$(mktemp -d)" || exit 2
trap 'rm -rf "$work"' EXIT

if [ "$mode" = "apply" ]; then
  say "Chế độ --apply: đổi cấu hình GitHub; giá trị cũ ghi vào docs/ops/perm-setup-<ngày>.json trước mỗi thay đổi."
else
  say "Chế độ kế hoạch (mặc định): chỉ in, không đổi gì. Chạy lại với --apply để làm."
fi

failed=0
if command -v gh >/dev/null 2>&1; then
  step_scopes || failed=1
  if check_repo; then
    step_ruleset || failed=1
    step_secret || failed=1
  else
    failed=1
  fi
else
  step "GitHub"
  say "  thiếu gh (cài GitHub CLI rồi chạy lại): bỏ các bước scope, ruleset, secret"
  failed=1
fi
print_automode_sample

if [ "$mode" = "plan" ]; then
  exit 0
fi
if [ -n "$backup" ]; then
  say ""
  say "Đường lùi: $backup"
fi
exit "$failed"
