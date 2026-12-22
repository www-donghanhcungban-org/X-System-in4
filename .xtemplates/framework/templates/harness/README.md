---
title: Adapter hook cho công cụ agent khác
kind: index
updated: 2026-12-02
---

# Adapter hook cho công cụ agent khác Claude Code (ADR-0064 lát B)

> Mỗi file là cấu hình hook của một công cụ, gọi cùng một adapter `.xtemplates/scripts/xt_adapter.py <host>`: adapter đổi
> payload của host sang schema trung lập của `guard.py core` rồi trả quyết định theo giao thức chặn của host. Luật chỉ
> nằm ở guard của khung (`.claude/hooks/guard.py`) — dự án cần harness `.claude/` đã cài. `install.py --harness
> codex,gemini,…` chép vào đúng chỗ (copy-if-absent; Gemini gộp khoá `hooks` vào `.gemini/settings.json`). Payload, cách
> chặn, cách xử lý lỗi/hết giờ từng host: `research/2026-11-02-multi-provider-harness.md` §9.
> **Tin cậy:** Codex (`/hooks` theo hash), Gemini (fingerprint), Grok (`/hooks-trust`) bỏ qua hook dự án tới khi người
> tin cậy — cài xong phải làm bước này một lần.
> **Khác Claude Code — tool ĐỌC file không qua adapter:** matcher các host chỉ gồm shell/ghi/MCP, nên `deny Read(**/.env)` chỉ
> có ở lớp quyền Claude (`.claude/settings.json`). Host khác dùng ignore/permission riêng của host (vd `.cursorignore`,
> `.geminiignore` — <https://cursor.com/docs/context/ignore-files>, <https://geminicli.com/docs/cli/gemini-ignore/>, đọc
> 2026-11-03) để chặn đọc bí mật (AUD-DOC-214). Sàn chung cho mọi công cụ vẫn là git hook ([`../git-hooks/`](../git-hooks/README.md)).

**Mức hỗ trợ** (thang stored METHOD.md §2; ADR-0068 lát D — "hỗ trợ" chỉ khi `checks-run` với payload thật kèm bản + ngày
ở `tests/fixtures/harness/<tool>/`): Claude Code — hỗ trợ (hook gốc của khung) · Codex, Gemini, Cursor, Copilot, Grok,
OpenCode — **thử nghiệm**: adapter chạy với payload dựng theo tài liệu host (`tests/test_adapters.py`), chưa có payload
thật (2026-11-05: Codex CLI 0.147.0 có trên máy dev nhưng chạy nó tốn hạn mức tài khoản của chủ dự án — chờ chủ dự án).

| File | Chép tới | Ghi chú |
|---|---|---|
| [`codex-hooks.json`](codex-hooks.json) | `.codex/hooks.json` | `PreToolUse`; matcher gồm cả `shell`/`exec_command` mà adapter nhận (tên tool thật của bản đang dùng: chưa xác minh 2026-11-03 — research §9 chỉ có `Bash`/`apply_patch`); `apply_patch` xét từng file trong thân patch; hết giờ hoặc lỗi không phải exit 2 thì Codex cho tool chạy (fail-open), nhưng exit 2 là chặn — chạy Codex ngoài repo git thì `$(git rev-parse --show-toplevel)` rỗng, lệnh thành `python3 -I -B "/.xtemplates/scripts/xt_adapter.py"` (không có tệp → exit 2) và Codex **chặn mọi tool khớp matcher**. Cùng `--harness codex`: skill và agent sinh từ `.claude/` (mục dưới) |
| [`gemini-settings.json`](gemini-settings.json) | `.gemini/settings.json` (gộp `hooks`) | `BeforeTool`; tên MCP `mcp_<server>_<tool>` tách ở `_` đầu |
| [`cursor-hooks.json`](cursor-hooks.json) | `.cursor/hooks.json` | `preToolUse` với `failClosed: true`; Cursor cũng nạp `.claude/settings.json` (Third-Party Imports) — hook Claude chạy thêm, không hại |
| [`copilot-xt.json`](copilot-xt.json) | `.github/hooks/xt.json` | `preToolUse` (lỗi = chặn, hết giờ = cho qua); Copilot cũng đọc `.claude/settings.json` — chạy hai lần, quyết định vẫn đúng |
| [`grok-xt.json`](grok-xt.json) | `.grok/hooks/xt.json` | `PreToolUse` (chỉ deny tường minh chặn); matcher gồm tên thật `run_terminal_command`/`search_replace` (research §9) ngoài bí danh tên Claude — `write_file` vẫn chưa xác minh (2026-11-03); hook `.claude` cũng được nạp khi đã tin cậy |
| [`opencode-xt.ts`](opencode-xt.ts) | `.opencode/plugins/xt.ts` | OpenCode **1.x** (`--harness opencode`, mặc định): plugin `tool.execute.before`, `throw` khi deny; hook có thể không chạy ở `opencode run` (chưa xác minh bản 1.19.5) |
| [`opencode-v2-xt.ts`](opencode-v2-xt.ts) | `.opencode/plugins/xt.ts` | OpenCode **2.x** (`--harness opencode2`), **thử nghiệm**, chưa chạy thật trên 2.x: `Plugin.define` của `@opencode/plugin`, `ctx.tool.hook("execute.before")` gửi `xt_adapter.py opencode2`, `throw` khi deny; `"execute.after"` nhớ thư mục tool `cd` đã tới (`cwds`) để đường tương đối được xét ở đó; adapter lỗi → chặn tool chạy lệnh/ghi. Cách chặn đọc từ mã nguồn tag v2.4.3, tài liệu chưa ghi. **Không có hook đầu phiên**: 2.x chưa có hợp đồng như SessionStart nên mẫu không nạp PROGRESS |

## Ma trận host (T-5118; nguồn: bản đối chiếu host trong research của repo khung ngày 2026-11-28, mục 4.2, mức b; không đi theo vào dự án đích)

Cột "Đã đọc" là bản và ngày. Ngày 2026-12-02 = tra lại hôm nay bằng `gh api repos/<chủ>/<repo>/releases` (bản phát hành GitHub, không phải gói npm) và README Gemini CLI qua `gh api …/readme`; ngày 2026-11-28 = lấy từ research, chưa tra lại. Cột hook và nơi đọc skill của mọi hàng lấy từ research, chưa tra lại hôm nay. Mọi host ngoài Claude Code vẫn **thử nghiệm** (chưa có payload thật, ADR-0064/0068).

| Host | Đã đọc | Sự kiện chặn trước tool | Đọc gì của `.claude/` | Nơi đọc skill | Adapter |
|---|---|---|---|---|---|
| Claude Code | 2.1.332 (2026-11-28) | 34 sự kiện; hook lỗi không chặn nếu thiếu `onFailure: "block"` | — (host gốc) | `.claude/skills` | hỗ trợ |
| Codex CLI | `rust-v0.173.0` (2026-12-02; research: 0.172.0) | `PreToolUse`; `ask` chưa hỗ trợ | không | `.agents/skills` (gương ADR-0082) | thử nghiệm |
| Cursor | CLI 2026.11.19 (2026-11-28) | `preToolUse` (`deny`, `failClosed`) | `.claude/skills`, `.claude/agents`, hook `.claude/settings.json` | `.claude/skills` thẳng | thử nghiệm |
| Copilot CLI | 1.0.118 (2026-12-02; research: 1.0.117) | `preToolUse`: lỗi = chặn, hết giờ = cho qua | `.claude/skills`, hook `.claude/settings.json`, `CLAUDE.md`, `AGENTS.md` | `.claude/skills` thẳng | thử nghiệm |
| Gemini CLI | 0.71.1 (2026-12-02, phát hành 2026-11-24) | `BeforeTool` | không; `AGENTS.md` chỉ khi khai `context.fileName` | `.gemini/skills` hoặc `.agents/skills` (gương ADR-0122, T-5114) | thử nghiệm |
| OpenCode | GitHub `v2.4.3` (2026-12-02); npm `opencode-ai` 1.19.6 (2026-11-28) | dòng 2.x: `ctx.tool.hook("execute.before", …)`; dòng 1.x: `"tool.execute.before"` | `.claude/skills`; `CLAUDE.md` khi thiếu `AGENTS.md` | `.claude/skills` thẳng | thử nghiệm (1.x: `opencode`; 2.x: `opencode2`) |
| Grok CLI | chưa tra lại | `PreToolUse` | hook `.claude` khi đã tin cậy | chưa xác minh | thử nghiệm |

- **Skill:** Cursor, Copilot, OpenCode đọc thẳng `.claude/skills` nên không có gương; Codex và Gemini đọc `.agents/skills` do `install.py` sinh (mục dưới).
- **OpenCode — hai dòng, chọn bằng cờ** (`T-5119`; nguồn: research của repo khung ngày 2026-12-02 về plugin OpenCode 2.x, tài liệu qua tóm tắt thứ cấp và mã nguồn tag v2.4.3 đọc nguyên văn; không đi theo vào dự án đích). [`opencode-xt.ts`](opencode-xt.ts) theo API plugin dòng **1.x** (gói `@opencode-ai/plugin`); plugin V1 không chạy ở V2. Dòng **2.x** dùng [`opencode-v2-xt.ts`](opencode-v2-xt.ts) (gói `@opencode/plugin`). Bộ cài **không dò** phiên bản OpenCode: `--harness opencode` (mặc định như trước) hoặc `--harness opencode2`; chọn cả hai → lỗi, mã thoát 2. Khác nhau giữa hai dòng:

  | | 1.x | 2.x |
  |---|---|---|
  | Khoá cấu hình plugin trong `opencode.json(c)` | `plugin` | `plugins` (đường cục bộ trỏ tới thư mục) |
  | Thư mục nạp tự động của dự án | `.opencode/plugins/` (tài liệu v1 ở tag v2.4.3) | `.opencode/plugins/` và `.opencode/plugin/` (mã nguồn quét cả hai) |
  | Dạng plugin | hàm trả object hook | `export default Plugin.define({ id, setup(ctx) })` |
  | Chặn tool | `"tool.execute.before"` ném lỗi | `ctx.tool.hook("execute.before")` ném lỗi (theo mã nguồn; tài liệu chỉ ghi `ctx.permission.hook("evaluate")`, hook này không có tên tool hay nguyên lệnh) |

  Cả hai mẫu cài vào `.opencode/plugins/xt.ts` (đường guard rào). Đổi dòng ở dự án đã cài: bộ cài không đè tệp đang có — bản dòng mới nằm ở `xt.ts.xtemplates-new`; người thay tay bằng Edit/Write (guard chặn ghi đường này qua Bash). Bot nâng khung cài lại theo dòng 1.x (manifest chỉ ghi đường đích), nên dự án 2.x nhận bản đề xuất ở `.xtemplates-new`, không bị đè.
- **Gemini CLI đổi đối tượng dùng:** README dự án (đọc 2026-12-02) nói dành cho Gemini Code Assist Standard/Enterprise và Code Assist for GitHub; truy cập miễn phí và Google AI Pro/Ultra chuyển sang Antigravity CLI (`agy`) từ 2026-06-18. Antigravity CLI **chưa có adapter** ở khung; `gemini-settings.json` chỉ áp dụng cho `gemini`.
- **Copilot cloud agent** chỉ đọc `.github/hooks/*.json` và coi `ask` là `deny` (research, chưa tra lại hôm nay).
- **Còn mở:** hook có chạy ở chế độ không người (`-p`, `codex exec`, `opencode run`) hay không — tài liệu các host chưa nói.

Tệp ở cột "Chép tới" (khi đã cài — tệp có thật; `.codex/hooks.json` luôn) là hàng rào như `.claude/settings.json`
(AUD-SEC-987/989): Bash ghi/xoá/dời hay git lấy từ rev khác chỉ mục/HEAD → guard chặn (HOOK_BYPASS); sửa bằng
Edit/Write hoặc chạy lại `install.py --harness`.

## Codex: skill và agent sinh từ `.claude/` (ADR-0082)

**Gemini (ADR-0122):** `--harness gemini` cũng sinh gương skill `.agents/skills/<tên>/SKILL.md` (Gemini CLI đọc bí danh này, không đọc `.claude/skills`; đọc 2026-12-02), cùng luật hash, `kept-own` và symlink như Codex, nhưng không sinh `.codex/agents` hay `.codex/hooks.json`. `--harness codex,gemini` sinh mỗi tệp một lần; hash vẫn ở `codex_files`. Cursor, Copilot, OpenCode đọc thẳng `.claude/skills` nên không có gương.

`--harness codex` ngoài `.codex/hooks.json` còn sinh, từ `.claude/` của dự án sau bước harness (nguồn duy nhất):
`.agents/skills/<tên>/SKILL.md` — bản sao byte của skill khung; `.codex/agents/<tên>.toml` — `name`, `description`,
`model_reasoning_effort` (từ `effort`), `developer_instructions` (thân tệp, giữ đường `.claude/…`), không `model` (agent
thừa hưởng model của phiên) trừ khi thêm `--codex-models`: `model` lấy từ `model-tiers.json` theo vai (ADR-0114). Bộ cài ghi lựa chọn vào manifest và giữ khi cài lại, kể cả khi bot nâng khung. Dùng `--no-codex-models` để trở về thừa hưởng. Chỉ skill/agent khung cài (trừ skill bị `.claude/commands/` che); ghi như file harness:
chưa có → chép, còn đúng hash lần trước → cập nhật, dự án đã sửa → `kept-own`/`.xtemplates-new`; không ghi/đọc xuyên
symlink; hash ở `codex_files` của `.xtemplates/manifest.json`; `--plan` liệt kê ở `codex_harness` (kèm `reason` khi bỏ
qua). Tệp Codex là sản phẩm sinh từ `.claude/`: tệp trùng đầu ra sinh được ghi nhận vào `codex_files` (như tệp harness
trùng bản khung) và **đi theo** `.claude/` ở các lần cài sau — kể cả khi `--force-harness` thay nguồn; chỉ tệp KHÁC bản
đã ghi nhận mới được giữ, bản sinh ra `.xtemplates-new`. Lần cài Codex đầu (chưa ghi nhận): gương dự án tự có KHÁC đầu ra sinh được giữ
kèm `.xtemplates-new` (cả với `--force-harness`), trừ khi CHẮC CHẮN là bản khung đã cài theo manifest harness (skill:
trùng hash nguồn khung đã ghi; agent: nguồn `.md` chưa sửa và gương trùng bản sinh từ nó) thì cập nhật tại chỗ. Agent chỉ nhận frontmatter YAML phẳng (`khoá: giá trị` một dòng, giá trị
trơn hoặc nháy không thoát; `name`/`description`/`effort` trơn có kiểu YAML như `null`, `true`, số, ngày phải đặt trong
nháy); khối `|`/`>`, khoá lồng, nháy có thoát, chú thích cuối dòng, ngắt dòng lạ… → bỏ qua kèm cảnh báo nêu dòng, giữ
bản cũ. Sửa skill/agent ở `.claude/` thì chạy lại `install.py --harness codex`. Repo khung: `python3 scripts/install.py .
--sync-codex` luôn sinh model theo bảng vai (tệp ĐÃ track dưới `.agents/`, `.codex/` phải do bộ sinh tạo — thừa thì exit 1; tệp chưa track như
`.DS_Store`, `.codex/config.toml` cục bộ chỉ cảnh báo; không xoá gì).

**Tin cậy:** hook dự án chỉ chạy sau khi người tin cậy bằng `/hooks` (theo hash — đổi `hooks.json` phải tin cậy lại);
chưa tin cậy thì Codex bỏ qua cả lớp `.codex/`. **Giới hạn:** chỉ `PreToolUse` (không Stop hook — vòng "chạy đến khi
xong" của `/autopilot` không có ở Codex, dùng `loop run --agent codex`); `ask` không hỗ trợ (`XT_GUARD_POLICY=strict`: adapter đổi `ask` thành chặn ở mọi host); khi agent kế thừa cùng model phiên, luật `LOOP-ORCH-005` đòi effort reviewer cao hơn và effort thực tế của cả hai phải được khai; `maxTurns` (reviewer 120) **không** sang Codex (`agent_toml` không map, khoá TOML chưa xác nhận); tool đọc tệp không qua adapter; mức hỗ trợ vẫn **thử nghiệm**.
Từ ADR-0098, bậc model của từng agent nằm ở [`model-tiers.json`](model-tiers.json) (bảng bậc theo nhà cung cấp và vai); agent Codex dùng bảng này trong gương khung và ở dự án bật `--codex-models`. Reviewer ghim `high`, executor thường mặc định `medium` khi ghim model, executor sâu dùng `medium` ở cùng bậc với reviewer.

## Bảng bậc model theo harness (ADR-0098, D-559)

Review và rà code dùng **bậc thấp hơn đúng một nấc so với bậc cao nhất** của harness (`top-1`); model nhẹ nhất (`bottom`) chỉ cho tra cứu chỉ đọc (`explore`) và việc cơ học có Gate máy (`executor-mech`, D-605); phiên chính là model người dùng chọn, khung khuyến nghị `top-2`, không ép (`LOOP-ORCH-019`, ADR-0172). Dữ liệu và ngày đọc ở `model-tiers.json`; các ID Codex được đối chiếu với danh mục CLI ngày 2026-11-27 và so theo bậc của X-Templates (ADR-0114).

| Harness (adapter) | `top` | `top-1` (rà code) | `bottom` (tra cứu, cơ học) | Trạng thái bậc |
|---|---|---|---|---|
| Claude Code (`.claude/`) | `claude-fable-5-2` | `claude-opus-5-5` | `claude-haiku-5-5` | đã xác minh; agent đồng bộ qua `model:` |
| Codex CLI (`codex-hooks.json`) | `gpt-6.2-astra` | `gpt-6.2-sol` | `gpt-6-luna` | bậc X-Templates; `top-2` là `gpt-6.1-terra` |
| Gemini CLI (`gemini-settings.json`) | chưa xác minh | chưa xác minh | chưa xác minh | Carbon/Argon cùng giá; CLI có thể đã đổi sang Antigravity |
| Grok CLI (`grok-xt.json`) | `grok-4.7` | `grok-4.6` (cùng giá) | `grok-4.3` | chưa xác minh model CLI hỗ trợ |
| Cursor (`cursor-hooks.json`) | theo nhà cung cấp của model đã chọn | như vậy | Composer 2.5 | dùng bảng của nhà cung cấp tương ứng |
| Copilot CLI (`copilot-xt.json`) | theo nhà cung cấp | như vậy | Haiku 5.5 / GPT-6 Luna | hệ số premium request chưa xác minh |
| OpenCode (`opencode-xt.ts`) | theo nhà cung cấp cấu hình | như vậy | — | chưa tra |

**Harness chỉ có một hoặc hai bậc, hoặc `top-1` cùng giá với `top`:** rà bằng chính bậc đỉnh với effort cao hơn người viết; người viết đã ở effort cao nhất thì reviewer khác nhà cung cấp; không có thì `pr reviewed --inconclusive` + `loop defer`. Không hạ cổng bằng cách ghi rà sạch.
