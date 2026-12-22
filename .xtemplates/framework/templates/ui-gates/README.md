---
title: Mẫu cổng render UI (Playwright + axe)
kind: template
updated: 2026-12-22
---

# Mẫu cổng render UI

> Cổng đo trên bản render thật cho dự án web. Chạy axe theo tag WCAG 2.2, kiểm tràn ngang và đo tương phản chữ của điều
> khiển ở trạng thái mặc định, hover và focus-visible. Bổ sung cho `xt.py contrast` khi nền ảnh, lớp phủ hoặc trạng thái
> tương tác làm đổi màu thấy trên màn hình. Mục tiêu [`UX-A11Y-001`](../../06-design-ux/accessibility.md),
> `UX-A11Y-013`, `UX-A11Y-028` và `UX-A11Y-029`.

## Cách dùng

1. Chép `verify-render.mjs` vào `scripts/` của dự án, nơi tìm thấy `node_modules` của dự án.
2. Chạy `npm i -D --save-exact playwright@1.66.0 @axe-core/playwright@4.14.1 playwright-core@1.66.0` và commit lockfile
   (bản khung chạy thật ở `tests_e2e/verify-render-deps/package.json`, đọc 2026-12-19; bản npm `latest` lúc đó là
   Playwright 1.66.1, chưa được chạy với cổng này).
   Trong CI, chạy `npm ci` rồi `npx playwright install --with-deps --only-shell chromium`. Có thể đặt
   `XT_CHROMIUM=/đường/dẫn/chromium` để dùng Chromium đã cài.
3. Chạy sau bước build và khởi động server. Truyền URL của từng trang và trạng thái giao diện cần kiểm kể cả lỗi và
   dialog. Có thể truyền tệp HTML cục bộ.

```sh
node scripts/verify-render.mjs http://localhost:3000/ http://localhost:3000/login --themes light,dark --strict
```

| Tuỳ chọn | Mặc định và ý nghĩa |
|---|---|
| `--widths 320,280` | Danh sách viewport bổ sung, tính bằng CSS px. Luôn có 1280 × 800. Tất cả viewport cao 800 px. |
| `--themes light,dark` | Mặc định `light`. Mô phỏng `prefers-color-scheme` của trình duyệt cho từng theme. |
| `--limit 60` | Đo tối đa 60 điều khiển nhìn thấy trong mỗi viewport và theme. Điều khiển nằm ngoài giới hạn được báo `UNMEASURED`. |
| `--tags …` | `wcag2a,wcag2aa,wcag21a,wcag21aa,wcag22aa`. Truyền cờ này thay toàn bộ bộ tag mặc định, không cộng thêm. |
| `--strict` | Bật ở cổng phát hành để `UNMEASURED` chưa có ngoại lệ làm đỏ. |
| `--exceptions <file.json>` | Đọc ngoại lệ hữu hạn cho các phép đo chưa thực hiện được. |
| `--reference <thư mục>` | So ảnh cả trang (từng viewport và theme) với ảnh tham chiếu đã duyệt ở thư mục này, tên `<sha256>__<rộng>__<theme>.png`. Khóa băm dùng URL đầy đủ (kể cả cổng, query và fragment) hoặc đường dẫn tệp tương đối từ thư mục chạy kèm query và fragment. Giữ URL và thư mục chạy ổn định. Với ảnh theo tên cũ, tạo lại bằng `--update-reference` và duyệt ảnh trước khi dùng. Thiếu ảnh là `UNMEASURED`; khác kích thước là `SIZE`; tỉ lệ điểm ảnh lệch quá ngưỡng là `DIFF`. Cần `frame-metrics.mjs` cạnh script. |
| `--update-reference` | Cùng `--reference`: ghi ảnh hiện tại làm ảnh tham chiếu (không so). Chỉ chạy khi chủ ý đổi giao diện; ảnh mới đi vào PR để người duyệt diff của ảnh. |
| `--max-diff 0.001` | Tỉ lệ điểm ảnh lệch tối đa (0–1) cho `--reference`; một điểm ảnh lệch khi có kênh RGB chênh quá 8/255. |
| `--frames` | Mặc định tắt. Chụp 4 khung của từng `canvas`/`video` nhìn thấy và đo tất định bằng [frame-metrics.mjs](frame-metrics.mjs) (chép tệp này cạnh `verify-render.mjs`). Xem mục "Đo canvas, video, 3D". |

Mỗi tổ hợp viewport và theme tải trang mới trước khi chạy axe, kiểm tràn ngang và đo tương phản theo từng trạng thái.
Dòng `CONTRAST` đếm phần tử đã đo và chưa đo cho từng trạng thái. Dòng `AXE` đếm cặp phần tử và rule trong trạng thái
mặc định. `measured` gồm cả vi phạm đã đo, `unmeasured` gồm cả trường hợp đã có ngoại lệ và `exempted` đếm phần có ngoại lệ.
Với nền trong suốt, phép đo ghép màu với màu hệ thống `Canvas` theo `color-scheme` thực tế ở gốc tài liệu.
Nếu Chromium không xác định được màu `Canvas` đục, phép đo được báo `UNMEASURED`.

Exit 0 khi không có vi phạm đã đo và điều kiện nghiêm ngặt đã chọn được đáp ứng. Exit 1 khi có vi phạm đã đo hoặc
`--strict` còn `UNMEASURED` chưa miễn. Exit 2 khi cấu hình sai hoặc cổng không chạy hết, ví dụ thiếu Chromium, thiếu
phụ thuộc, lỗi tải trang hoặc phản hồi HTTP không phải 2xx. Điều khiển vô hiệu (`:disabled`, kể cả trong `fieldset`
vô hiệu) nằm ngoài phạm vi đo. Báo cáo vẫn ghi `UNMEASURED` khi ngoại lệ được áp dụng. Định danh `target` trong báo cáo
bỏ userinfo, query và fragment (đánh dấu `[đã che]`), cả trong thông điệp lỗi của trình duyệt; ngoại lệ vẫn khớp theo URL
đầy đủ. Transition và animation hữu hạn được kết thúc trước khi đọc màu; hoạt ảnh vô hạn chạm tới điều khiển thì báo
`UNMEASURED`.

## Ngoại lệ có bằng chứng

Sao chép đúng phạm vi từ dòng `UNMEASURED` vào tệp JSON. `target` là URL hoặc đường dẫn dùng khi gọi lệnh, chuẩn hoá từ
thư mục chạy lệnh. `width` là số nguyên dương, `theme` là `light` hoặc `dark`, `state` là `default`, `hover` hoặc
`focus` (focus-visible). `element` khớp định danh in trong báo cáo. `check` là `contrast`, `reflow` hoặc `axe:<rule>` ở
`default`. Mỗi phạm vi cần một lý do và đường dẫn hoặc URL tới bằng chứng đo tay. Hạn `expires` là ngày UTC có thật
dạng YYYY-MM-DD, còn hiệu lực hết ngày đó.

```json
{
  "schema": 1,
  "exceptions": [
    {
      "target": "http://localhost:3000/login",
      "width": 320,
      "theme": "light",
      "state": "hover",
      "check": "contrast",
      "element": "#signin",
      "reason": "Gradient cần phép đo tay tại vị trí chữ",
      "evidence": "docs/reviews/ui-login.md#contrast-hover",
      "expires": "2026-12-31"
    }
  ]
}
```

Phạm vi dùng giá trị chính xác, không có wildcard hoặc mục trùng (`*` đã escape bằng `\`, như `#star\*name`, là ký tự thật). Ngoại lệ hết hạn và không dùng được in riêng. Ngoại lệ
chỉ áp dụng cho `UNMEASURED`. Mọi vi phạm axe, reflow hoặc tương phản đã đo vẫn làm đỏ.

## Giới hạn

- Đo chữ của `a[href]`, `button`, `input`, `select`, `textarea`, `[role=button]`, `[tabindex]`. Trạng thái
  `disabled` được miễn theo WCAG 1.4.3. Dùng phép kiểm bổ sung cho viền/icon, `active` và `selected`.
- Phần tử chưa đo gồm nền ảnh/gradient, độ mờ/bộ lọc/hoà trộn ở bất kỳ tổ tiên nào, chữ trong suốt
  (`-webkit-text-fill-color`, `color: transparent`), `::before`/`::after` có nền, định vị tuyệt đối hay độ mờ riêng, khung
  con không có nền đục, trạng thái không kích hoạt được và trường hợp axe yêu cầu xem lại bằng tay.
- Mỗi điều khiển được đo theo chữ của chính nó, của phần tử con đang hiển thị có chữ và của `::before`/`::after` có chữ;
  kết quả đo được tệ nhất quyết định, và một phần chưa đo không che vi phạm đã đo ở phần khác. Cổng đi theo cây phẳng
  (slot đã có nội dung gán thì bỏ phần dự phòng; shadow `closed` không đọc được nên điều khiển trong đó không được duyệt) và
  duyệt từng iframe (định danh `frame[N] …`, N là thứ tự khung theo Playwright, có thể đổi khi khung chèn động). Điều khiển
  trong shadow root báo `element=null` nên chưa khai ngoại lệ được.
- 320 CSS px là ngưỡng reflow WCAG 2.2 SC 1.4.10. 280 CSS px là phép thử căng của khung. Ở khổ ≤ 400 px, vùng
  `overflow:hidden|clip` cắt chữ giữa dòng là vi phạm `reflow`; chữ nằm hẳn ngoài khung cắt (carousel hay nội dung ẩn có
  chủ ý) báo `UNMEASURED` để người xem và khai ngoại lệ (`check: reflow`). Bỏ qua điều khiển form, chữ ẩn thị giác (`clip`,
  hộp ≤ 1 px) và phần chữ cắt có `text-overflow: ellipsis`. Vùng `overflow-x: auto|scroll` có nội dung cần cuộn ngang
  báo `UNMEASURED`, kể cả `body` khi tự cuộn độc lập. Tràn ngang của viewport được đo ở tài liệu gốc. Pseudo
  `::before` hoặc `::after` có nội dung rỗng và nét vẽ trong vùng đang tràn hoặc có mép cắt nằm trong padding box
  cũng báo `UNMEASURED` để xem thủ công. Chữ sinh bởi `content` khác rỗng của `::before`/`::after` (chuỗi, `counter()`,
  `attr()`) không nằm trong cây DOM nên cổng không đo được vết cắt: trong vùng như trên nó báo `UNMEASURED` (không phải
  "đạt"), trừ khi chữ DOM của cùng vùng đã bị đo là cắt. Cổng xét màu, viền, outline, bóng và ảnh nền theo CSS đã tính. Màu, bóng
  và gradient hoàn toàn trong suốt được bỏ qua. Ảnh nền có điểm ảnh chưa đọc được vẫn cần kiểm thủ công.
  Báo tối đa 20 chẩn đoán chi tiết mỗi viewport và theme, ưu tiên vi phạm cắt chữ. Kết quả strict vẫn tính các vùng
  chưa đo được nằm ngoài phần hiển thị. Ngoại lệ reflow trong shadow root mở dùng đường dẫn riêng qua host và
  từng phần tử. Dùng định danh báo từ lượt chạy mới để thay ngoại lệ cũ dùng chung tên tag.
  Phép kiểm chỉ xét chiều ngang trong tài liệu chính. Cổng đi vào shadow root mở và nội dung slot thực tế
  (báo `REFLOW … shadow_measured=N`); host có shadow
  `closed` không đo được nên báo `UNMEASURED … not_measured` (phần tử `shadow[closed]`, khai ngoại lệ được), không coi là
  đạt. Ảnh/video/canvas/svg thò ra khỏi khung cắt báo `UNMEASURED` (cắt ảnh thường có chủ ý).
- Ý tưởng cổng đo trên bản render tham khảo `plugin87/ux-ui-agent-skills` (MIT) qua stored 06 §7d. Mã viết cho khung.

## Đo canvas, video, 3D (`frame-metrics.mjs`, UX-VISUAL-008)

[frame-metrics.mjs](frame-metrics.mjs) là mô-đun thuần, tất định, không cần trình duyệt: nhận khung RGBA đã chụp và
trả `PASS`/`FAIL`/`UNMEASURED` cùng số đo. Phép đo: `BLANK` (một màu chiếm gần hết khung), `FROZEN` (phương sai của cả độ sáng và độ đục theo
thời gian dưới ngưỡng khi cảnh phải chuyển động), `NONDETERMINISTIC` (hai lần dựng cùng đầu vào lệch quá ngưỡng; kèm băm
sha256 của cảnh), `TEXT_OVERLAP` (hộp chữ chồng nhau). Thiếu đầu vào cho phép đo được yêu cầu, hoặc không đo gì, là
`UNMEASURED`, không bao giờ `PASS`. Không có điểm thị giác do người hay agent chấm. Bài đỏ/xanh:
`node --test tests_e2e/frame_metrics.test.mjs`.

Cổng render nối vào mô-đun này qua cờ `--frames` (mặc định tắt, nên không đổi hành vi cũ): với mỗi `canvas`/`video` nhìn
thấy, cổng chụp 4 khung cách nhau 150 ms bằng Chromium thật, thu nhỏ còn tối đa 128 px, rồi chạy `evaluateFrames`. Dòng `FRAMES` đếm số phần tử đã đo. `BLANK` luôn được kiểm;
`FROZEN` chỉ kiểm khi phần tử có thuộc tính `data-xt-motion` (cảnh phải chuyển động). Cổng cuộn tới video và đợi một khoảng
hữu hạn để video bắt đầu phát. Video chưa có khung hình hoặc phần tử vượt `--limit` báo `UNMEASURED`. Cổng đọc điểm ảnh
nội tại của canvas và video để loại nền CSS và viền.
Khi bitmap có kích thước bằng 0 hoặc bị trình duyệt chặn đọc, cổng báo `UNMEASURED`. Với WebGL, bộ đệm có thể bị xoá
sau khi hiển thị. Dùng cảnh kiểm thử giữ bộ đệm để đo.
Ngoại lệ có `check: "frames"`. Dùng chính xác đường dẫn trong báo cáo, với dạng `#host >>> #clip` trong shadow root mở và
tiền tố theo đường dẫn của mỗi iframe trên cây DOM, ví dụ `frame[#outer] frame[#inner] #clip`. Phần tử không định danh được
báo `element=null` và không nhận ngoại lệ. Khi đổi cấu trúc trang, kiểm tra lại định danh trước khi dùng ngoại lệ.
So ảnh cả trang dùng `--reference`. ID yêu cầu riêng cho 3D còn chờ ca kiểm thử thực tế.

## Bằng chứng native

Chạy [native-evidence.py](native-evidence.py) bằng Python 3.13 từ thư mục chứa báo cáo runner và ảnh
đã lọc dữ liệu riêng. Dùng một thư mục cho mỗi đích. Ví dụ cấu trúc `run.json` dưới đây dùng dữ liệu minh hoạ.
Thay mọi giá trị bằng kết quả thật, gồm SHA của bản được thử.

```json
{
  "target": "android", "os": "Android 16", "build": "42",
  "commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "fixture": "notes-v1", "task": "Khôi phục sau khi ra nền", "result": "pass",
  "report": "runner.xml", "image": "after.png",
  "runner": "Gradle connectedAndroidTest 1.2.3", "started_at": "2026-12-18T03:04:05Z",
  "device": "AVD", "runtime": "emulator", "text_size": "200%"
}
```

- Mọi trường là chuỗi có nội dung, thiếu hoặc thừa trường đều bị từ chối. `commit` là SHA đầy đủ chữ thường. `runner` ghi công cụ chạy và phiên bản, `started_at` ghi giờ bắt đầu theo UTC. `report` và `image` là hai tệp khác nội dung, không rỗng, nằm trong thư mục của `run.json`.
- `ios` và `android` dùng ba trường cuối, runtime là `physical`, `simulator` hoặc `emulator`. Thử gián đoạn khi nhập, chữ lớn và điều hướng quay lại. Ghi riêng chạy trên máy thật.
- `windows`, `macos`, `linux` thay ba trường cuối bằng `"window":"900x600", "scale":"150%", "input":"keyboard"`. Thử Tab, Esc, trả focus, đổi DPI và huỷ đóng cửa sổ khi còn nháp.
- Gán TOOL tới tệp trên (ở dự án đích: `.xtemplates/framework/templates/ui-gates/native-evidence.py`), SHA lấy độc lập từ bản dựng. Giữ hai tệp bằng chứng cùng thư mục khi kiểm.

```sh
python3 "$TOOL" build run.json --target android --commit "$SHA" > receipt.json
python3 "$TOOL" check receipt.json --target android --commit "$SHA" --digest "$DIGEST"
```

Mã 0 khi `result` khai pass và cấu trúc hợp lệ, 1 khi `result` khai fail, 2 khi dữ liệu sai, tệp lệch băm, `check` thiếu `--digest` hoặc receipt khác `--digest`.
DIGEST là SHA-256 của `receipt.json`, lấy bằng công cụ của hệ điều hành (ví dụ `sha256sum receipt.json`; công cụ nhận cả
dạng `<hex>  receipt.json` của `sha256sum` lẫn hex chữ HOA của `Get-FileHash`, chuỗi khác 64 ký tự hex thoát 2). Ghi nó vào
[baseline](../DESIGN-BASELINE.md) trước khi trình và truyền lại digest đã duyệt mỗi lần dùng lại.
`result` và các trường của `run` là lời khai của người chạy. Công cụ không đọc báo cáo runner, nên `check` bắt buộc
`--digest`: chỉ digest ghi ở baseline mới phát hiện việc sửa `result` trong receipt.
Công cụ không xác thực runner, không đọc hiểu ảnh và không tự duyệt.
Chưa chạy thì ghi Not tested. Biên nhận này tách riêng khỏi receipt web và triển khai.
