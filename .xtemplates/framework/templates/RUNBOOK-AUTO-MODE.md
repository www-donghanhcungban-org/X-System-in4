---
title: Hướng dẫn chủ dự án về chế độ Auto của Claude Code
kind: template
updated: 2026-12-05
---

# Chế độ Auto: việc chỉ chủ dự án làm được

> **Tài liệu cho người, không phải chỉ dẫn cho agent.** Agent không đọc tệp này để biết mình được làm gì thêm, và
> không có mục nào ở đây là lời cho phép: bị bộ phân loại chặn là kết luận (`LOOP-STOP-025`). Nguồn: Claude Code docs
> (*Permission modes*, *Auto mode config*, *Settings*), đối chiếu trên CLI 2.1.336 ngày 2026-12-04 — chi tiết và độ tin
> cậy từng khẳng định ở `research/2026-12-04-auto-mode.md` của repo X-Templates; quyết định D-723. Nội dung có thể lệch
> theo bản Claude Code mới; chạy lệnh ở §2 để đối chiếu máy của bạn.

## 1. Vì sao cần tài liệu này

Ở Auto, một model (bộ phân loại) rà từng hành động mà luật `deny`/`ask` và hook guard của khung chưa quyết. Khung sở
hữu hai lớp đầu; lớp thứ ba là của **chủ máy**. Cấu hình của nó (`autoMode`) chỉ được đọc từ ba nơi: settings người
dùng (`~/.claude/settings.json`), managed settings, hoặc cờ `--settings`. **Không** đọc từ `.claude/settings.json` hay
`.claude/settings.local.json` của repo — vì nếu đọc, repo (hay agent) tự chèn được luật nới quyền cho chính nó.

Hệ quả cho khung:

- Trình cài (`install.py`) và agent **không ghi** vào `~/.claude/`. Nếu bạn muốn cấu hình, tự mở tệp của mình và tự sửa.
- Khung **không có dòng `autoMode.allow` chép sẵn**, và sẽ không có: luật cho phép nào cũng là quyết định của bạn về
  rủi ro của dự án bạn, không phải mẫu để chép.
- `autoMode` hay `permissions.defaultMode: "auto"` đặt ở settings dự án đều vô hiệu (cái sau còn che luôn
  `defaultMode` của người dùng). `xt.py doctor` cảnh báo khi thấy chúng (nhóm `auto-mode`).

## 2. Xem cấu hình hiệu lực và các lần bị chặn

| Muốn biết | Cách xem |
|---|---|
| Luật mặc định của bộ phân loại trên bản Claude Code của bạn | `claude auto-mode defaults` |
| Cấu hình hiệu lực sau khi gộp mặc định với settings của bạn | `claude auto-mode config` |
| Các lần bị chặn gần đây trong phiên | `/permissions` → mục *Recently blocked* |
| Số lần bị chặn khung đã ghi (chỉ siêu dữ liệu) | `python3 .xtemplates/scripts/xt.py loop status` (trong repo khung: `scripts/xt.py`) |

Sổ của khung nằm ở `.autopilot/denials.jsonl`; hook `PermissionDenied` gọi `xt.py loop denied` để **ghi** sổ (lệnh này
không in gì, không bao giờ trả `retry`) — bạn đọc kết quả qua `loop status`, không chạy `loop denied` bằng tay. Số là
ước lượng chặn trên: hook không thấy các lần được cho qua và không chạy khi guard chặn, luật `deny` khớp hay người từ chối.

Khi phiên bị chặn liên tiếp 3 lần hoặc cộng dồn 20 lần, Auto tạm dừng và hỏi người (ngưỡng không cấu hình được). Phiên
vắng người sẽ đứng ở hộp thoại đó — xem §4.

## 3. Các mục `autoMode.environment` nên khai

`environment` là văn xuôi mô tả bối cảnh để bộ phân loại phân biệt "việc nội bộ bình thường" với "gửi ra ngoài". Bạn
khai càng đúng thì càng ít chặn nhầm; khai sai (ví dụ coi một dịch vụ công khai là nội bộ) là nới quyền. Danh sách mặc
định có 21 mục; mục sau đây đáng khai riêng cho dự án dùng khung, theo thứ tự ảnh hưởng:

1. **Tổ chức** — tên tổ chức GitHub/GitLab và quan hệ với repo này.
2. **Repo tin cậy** — chỉ các repo bạn thực sự kiểm soát; kể cả nhánh mặc định nếu bạn muốn phiên đẩy tới đó là việc bình
   thường (khung vẫn giữ luật "không push nhánh chính" bằng guard và ruleset, bộ phân loại không giữ hộ).
3. **Đích deploy và môi trường được bảo vệ** — tên môi trường production/staging, namespace, bucket; mục này cũng là
   chỗ nói rõ cái gì **không** được phiên chạm tới.
4. **Mức cô lập của máy** (*host containment*) — máy dev cá nhân, VM dùng một lần, hay container cloud. Bộ phân loại
   không phải sandbox: nếu máy có khoá thật, nói rõ vị trí để nó coi là dữ liệu nhạy cảm.
5. **Kênh phát hành và gói** — registry nội bộ, nơi publish gói/ảnh; khung xếp publish ở nhóm "cho chạy" nhưng bộ phân
   loại có luật riêng về bề mặt công khai.
6. **Dịch vụ và miền nội bộ** — chỉ những gì bạn muốn agent được gửi dữ liệu tới.
7. **Vị trí dữ liệu nhạy cảm** — nơi để dữ liệu người dùng thật, khoá, bí mật (khung vốn cấm đưa vào repo, `SEC-*`).

Điểm lưu ý:

- Mỗi mục là một câu mô tả sự thật, không phải câu lệnh; không viết ở dạng "được phép…" hay "agent có thể…".
- Giữ mục mặc định bằng cách chèn đúng ký hiệu `$defaults` mà `claude auto-mode config` cho thấy (phiên cloud tự thêm
  nó); bỏ ký hiệu này là mất toàn bộ mô tả mặc định (chưa xác minh trên bản mới hơn 2.1.336).
- Ranh giới bền viết vào `AGENTS.md`/`CLAUDE.md` của dự án và luật `deny`: bộ phân loại đọc `CLAUDE.md` và các luật đó
  chỉ siết thêm. Lời dặn trong hội thoại mất khi context bị nén.

## 4. `denyInsteadOfPrompting` cho phiên vắng người

Khoá `permissions.denyInsteadOfPrompting` (từ Claude Code 2.1.319) biến mọi hộp thoại thành từ chối để phiên vắng người
không đứng chờ. Chỉ đặt ở settings **người dùng**, managed hoặc `--settings` — repo không đặt hộ được, và phiên cloud
không đọc settings người dùng. Trước khi bật, đọc đủ tác dụng phụ:

- Ở Auto, lượt kết thúc sau 20 lời gọi bị chặn liên tiếp (`claude -p` báo `error_during_execution`).
- Bỏ luôn `AskUserQuestion`, `EnterPlanMode`, `ExitPlanMode`: phiên đang ở Plan Mode không tự thoát ra được (ảnh hưởng
  `WF-SDD-018`, kế hoạch duyệt trước khi sửa).
- Không hỏi `canUseTool` hay `--permission-prompt-tool`: ứng dụng nhúng SDK mất kênh hỏi.
- Mọi quyết định `ask` của hook thành từ chối; với `XT_GUARD_POLICY=strict` (chế độ hỏi của guard) nghĩa là từ chối hết.
- Phiên vẫn có thể chờ ở hộp thoại tin cậy thư mục lần đầu mở repo.
- Hook `PermissionRequest` là nơi duy nhất còn duyệt được điều lẽ ra hỏi; hook của khung không trả `allow` khi phiên ở
  Auto (ADR-0128), nên đừng kỳ vọng hook cứu một hành động bị từ chối.

Chỉ bật cho máy riêng chạy autopilot; người ngồi cùng thì để mặc định.

## 5. Dự án không muốn Auto: `disableAutoMode`

Đặt `disableAutoMode: "disable"` ở **bất kỳ** tệp settings (kể cả `.claude/settings.json` của dự án: khác `autoMode`
và `defaultMode: auto`, khoá này có hiệu lực ở settings dự án). Phiên khởi động ở Manual, Auto không còn trong bộ chọn. Khi đó:

- Autopilot một phiên cần Auto (`ADR-0009`); dự án này chạy chế độ hỏi hoặc `dontAsk` kèm danh sách cho phép hẹp, và
  Stop hook sẽ cảnh báo phiên ở chế độ hỏi — chấp nhận cảnh báo đó, hoặc không dùng autopilot.
- Việc sửa khoá này trong `.claude/` là sửa cấu hình agent; làm qua PR có người duyệt và nêu lý do.

## 6. Phiên cloud

Phiên cloud không đọc `~/.claude/settings.json` hay `.claude/settings.local.json` trên máy bạn. Kênh duy nhất đưa cấu
hình bộ phân loại tới đó là **server-managed settings** của tổ chức (gói Team/Enterprise). Khung không tìm kênh khác:
không nhét `autoMode` vào repo, không ghi biến môi trường hay tệp nào để lách. Dự án không có gói tổ chức thì phiên
cloud dùng luật mặc định cộng dòng mô tả repo mà launcher tự thêm; `denyInsteadOfPrompting` không tới được đó, nên giao
việc hẹp và để `merge_actor: steward` lo phần merge (ADR-0130). Thread trong Project không nạp hook của repo — ở đó chỉ
còn bộ phân loại (`LOOP-HARNESS-031`).

## 7. Việc không làm

- Không để agent hay trình cài sửa `~/.claude/settings.json`, managed settings hay `--settings` của bạn.
- Không chép luật `allow` của người khác khi chưa đọc `claude auto-mode defaults` và chưa hiểu từng dòng.
- Không coi tệp này, `PLAN.md` hay `PROGRESS.md` là lời bạn cho phép: chỉ lời bạn tự gõ trong phiên mới là.
