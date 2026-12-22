---
title: Thiết kế chuyển động tương tác chịu được gián đoạn
kind: method
updated: 2026-12-08
---

# Thiết kế chuyển động tương tác chịu được gián đoạn

> Phương pháp cho `/ui-motion`: biến thay đổi trạng thái thành chuyển động vẫn đúng khi người dùng
> thao tác nhanh, đổi ý hoặc rời màn hình. Dùng cho tương tác cần xử lý thời gian; không thêm cổng,
> reviewer hay thư viện mặc định. Định hướng toàn màn thuộc `/ui-design`, ma trận kiểm thuộc `/ui-verify`.

**Mục lục:** [Mục đích](#1-chọn-mục-đích-và-phạm-vi) · [Vòng đời](#2-mô-tả-trạng-thái-và-vòng-đời) ·
[Gián đoạn](#3-xử-lý-gián-đoạn-và-hủy) · [Gesture](#4-tách-gesture-khỏi-giai-đoạn-ổn-định) ·
[Phối hợp](#5-phối-hợp-nhiều-phần-tử) · [Ngữ nghĩa](#6-giữ-ngữ-nghĩa-và-giảm-chuyển-động) ·
[Hiệu năng](#7-tìm-nguyên-nhân-giật) · [Bằng chứng](#8-kiểm-bằng-tương-tác-và-thời-gian) · [Nguồn](#nguồn).

## 1. Chọn mục đích và phạm vi

Đọc brief, trạng thái, primitive, token và phiên bản thư viện hiện tại; tái hiện lỗi trước khi sửa.
Ghi ai thao tác, bằng bàn phím/con trỏ/cảm ứng, phần nào cần thay đổi và tần suất lặp lại.
Chọn mục đích như liên hệ nguồn với đích, giải thích sắp xếp hoặc xác nhận phản hồi; cho phép kết luận bỏ motion.
Tần suất cao là lý do giảm thời gian chờ, không phải quy tắc cấm mọi animation do bàn phím.

| Nhu cầu | Hướng chọn cơ chế | Điều cần chứng minh |
|---|---|---|
| Hai trạng thái đơn giản | Transition của nền tảng hoặc primitive có sẵn | Đổi đích giữa chừng vẫn liên tục |
| Kéo, thả, snap | Primitive gesture và cơ chế ổn định sẵn có | Theo tay, hủy được, kết thúc đúng ý định |
| Nhiều phần tử cùng thay đổi | Tiến độ/timeline chung khi quan hệ cần nó | Thứ tự rõ và tổng thời gian chờ phù hợp tác vụ |
| Minh họa hoặc vòng lặp trang giới thiệu | Chuỗi có trạng thái tĩnh đọc được | Nội dung rõ khi dừng; kiểm cả chỗ nối vòng |

Yêu cầu nền tảng giữ tại [chuyển động và thị giác](motion-and-visual-quality.md),
[trạng thái và phản hồi](ui-states-and-feedback.md), [accessibility](accessibility.md) và
[hiệu năng web](../07-frontend/performance-web-vitals.md). Không đặt lại ngưỡng của các nhà này.

## 2. Mô tả trạng thái và vòng đời

Ghi hợp đồng ngắn trong hồ sơ task; không tạo một bản đặc tả song song với SPEC/component hiện có.
Với mỗi tương tác, nêu trạng thái đầu/cuối, sự kiện, phần đang di chuyển, thời điểm được thao tác và hành vi khi bị ngắt.
Một panel có thể cần phân biệt đang vào, đang mở, đang thoát và đã tháo; dùng mô hình đủ cho component thật.
Tách trạng thái người dùng yêu cầu khỏi trạng thái trình bày: đang vẽ đóng không có nghĩa yêu cầu mở mới bị bỏ.

Trạng thái nghiệp vụ quyết định kết quả. Không đợi `setTimeout` theo duration để gửi dữ liệu, đổi quyền hay xác nhận thành công.
Completion chỉ kết thúc công việc trình bày thuộc đúng lượt chạy; định danh lượt chạy khi cần phân biệt callback cũ.
Nếu thư viện đã quản lý presence và hủy, dùng hợp đồng của nó, tránh dựng thêm máy trạng thái có cùng nhiệm vụ.
Xác định ai sở hữu focus, vùng bấm và tháo DOM; chuyển động không thay semantics của dialog/menu đang dùng.

## 3. Xử lý gián đoạn và hủy

Chọn chính sách theo ý nghĩa của sự kiện mới, rồi kiểm nó khi animation chưa kết thúc:

| Chính sách | Tình huống | Cách giữ đúng trạng thái |
|---|---|---|
| Đổi đích từ hiện trạng | Toggle, mở rồi đóng, đổi lựa chọn | Bắt đầu từ giá trị đang hiển thị, không nhảy về keyframe đầu |
| Hủy và kết thúc | Rời route, tháo component, hủy gesture | Dừng tác vụ trình bày và trả tài nguyên; kết quả nghiệp vụ theo luồng thật |
| Xếp hàng có chủ đích | Các bước thật sự phụ thuộc nhau | Giới hạn hàng đợi theo tác vụ; không tích tụ click do hiệu ứng chạy chậm |

Khi mở lại giữa lúc thoát, lượt thoát cũ không được tháo lượt mở mới. Kiểm trạng thái/định danh hiện hành
trước khi completion ghi state, tháo node hoặc trả focus; hủy tác vụ qua API nếu có, bỏ qua kết quả
promise đã lỗi thời và dọn timer của lượt cũ.
Với event kết thúc CSS, phân biệt phần tử và thuộc tính đích để event từ con không kết thúc nhầm lượt chạy.
Không giả định callback luôn tới: phần tử có thể bị tháo, animation bị hủy hoặc duration thành không.
Nhánh không chuyển động phải hoàn thành vòng đời trực tiếp; không treo logic chờ event vốn không xảy ra.

Giữ key/identity ổn định khi đổi view. Chuỗi mới thay thế phần đang chạy thuộc cùng tương tác thay vì chồng lên nó.
Khi đổi route/unmount, dọn listener, timer, animation và cập nhật trễ; các chuỗi không liên quan vẫn hoạt động bình thường.
Loop trang trí tạm dừng khi bề mặt không còn hiển thị và chỉ khởi động lại nếu component còn cần nó.

## 4. Tách gesture khỏi giai đoạn ổn định

**Đang giữ:** phần tử bám chuyển động tay/con trỏ, không thêm độ trễ easing vào việc theo tay.
Tái dùng primitive quản lý pointer; xử lý `pointercancel`, mất capture và xung đột cuộn theo hợp đồng của nó.
Chọn trục, vùng bắt đầu và quyền cuộn theo tác vụ; không tắt pan/zoom toàn trang để làm một gesture dễ viết hơn.
Giữ cập nhật mỗi frame ngoài render toàn cây khi nền tảng cho phép; state ứng dụng chỉ nhận thay đổi có ý nghĩa.

**Đã thả:** chọn snap/đích từ vị trí, vận tốc và ràng buộc đã đo; dùng easing hoặc spring theo cảm giác cần đạt.
Không lấy tham số từ demo làm hằng số cho mọi kích thước. Kiểm vùng kéo khi viewport hoặc nội dung đổi.
**Đã hủy:** trở về trạng thái được định nghĩa, dọn capture và tiến độ; không coi hủy là thả để xác nhận hành động.
Khi gesture thay đổi dữ liệu, việc xác nhận/hoàn tác vẫn theo luồng sản phẩm, không theo số frame đã chạy.

Panel, backdrop và phần tử liên quan cùng lấy một nguồn tiến độ nếu chúng mô tả cùng thao tác.
Nhiều timer riêng dễ lệch khi bị ngắt; các giá trị phụ thuộc nên được suy ra từ tiến độ đó.
Luôn giữ cách thao tác tương đương phù hợp bàn phím/công nghệ trợ giúp tại [accessibility](accessibility.md).

## 5. Phối hợp nhiều phần tử

Viết bảng ngắn gồm phần tử, vai trò, điểm bắt đầu, thời lượng và quan hệ với phần khác trước khi dựng chuỗi phức tạp.
Cho chuyển động cùng một đối tượng giữ nhịp thống nhất; cho phản hồi nhân quả xuất hiện khi người dùng cần hiểu kết quả.
Đặt origin và hướng theo control/vị trí/thao tác thực tế, có xét cách đọc và bố cục của dự án.
Không tạo thêm lớp chờ do parent vào xong rồi mới cho toàn bộ nội dung bắt đầu; không bắt người dùng chờ trang trí mới thao tác.

Đánh giá thời gian tới khi nội dung cần thiết dùng được, không chỉ duration của một item.
Nếu dùng stagger, giới hạn tổng độ trễ theo tác vụ và dữ liệu dài; phần tử thứ nhiều không đợi thêm theo chỉ số vô hạn.
Thứ tự đều hay không đều là lựa chọn của thiết kế, không là luật tuyệt đối. Tái dùng token và quy ước đã có.
Rút gọn chuỗi khi lặp lại thường xuyên; loại bỏ phần không giúp hiểu trạng thái trước khi tăng tốc toàn chuỗi.

## 6. Giữ ngữ nghĩa và giảm chuyển động

Lập đường chạy giảm chuyển động ngay cùng đường chạy thường: bỏ quãng di chuyển/độ trễ không cần thiết,
hiện trạng thái ổn định và giữ dấu hiệu cho biết kết quả. Fade ngắn chỉ dùng nếu phù hợp nhu cầu tiếp cận của dự án.
Mọi nhánh vẫn hoàn tất cleanup và tương tác; không chỉ giảm CSS duration trong khi logic vẫn chờ timer cũ.
Nếu chuỗi giải thích từng bước, cung cấp trạng thái/frame tĩnh đọc được thay cho việc bắt người dùng theo dõi chuyển động.

Không để opacity bằng không nhưng control còn bắt click/focus ngoài hợp đồng component.
Xử lý focus và `inert`/ẩn theo primitive, chuyển focus hợp lý trước khi vùng đang giữ focus bị vô hiệu hóa.
Không trì hoãn Escape, focus hoặc phản hồi bàn phím chỉ để phát hết hiệu ứng.
Nhãn, trạng thái bận và thông báo công nghệ trợ giúp phản ánh kết quả thật, không cập nhật theo mỗi frame.

## 7. Tìm nguyên nhân giật

Ghi trace của đúng tương tác, dữ liệu và môi trường có lỗi; phân biệt layout, paint, main-thread work và render lại.
Đối chiếu nguyên tắc chọn thuộc tính tại [chuyển động và thị giác](motion-and-visual-quality.md).
`transform`/`opacity` vẫn có thể giật khi chạy kèm công việc khác; tên thuộc tính không chứng minh đã được tăng tốc.
Tìm state cập nhật mỗi frame, đo DOM xen ghi style, biến CSS kế thừa đổi trên cây lớn hoặc lớp composite quá nhiều.
Chỉ thêm `will-change`, đổi cách chạy hoặc thư viện khi trace chỉ ra nguyên nhân và phép đo lại chứng minh tác dụng.
Kiểm phiên bản/API thật trước khi dùng nhận định về acceleration; không biến điều kiện của một phiên bản thành luật chung.
Throttling trên desktop không đại diện đầy đủ GPU/bộ nhớ của thiết bị đích; ghi giới hạn nếu chưa kiểm trên thiết bị đó.

## 8. Kiểm bằng tương tác và thời gian

Dùng `/ui-verify` với ma trận, suite và cổng hiện hành; bổ sung bằng chứng cho rủi ro motion của vùng vừa sửa.
Không thay các kiểm bắt buộc bằng bảng này, không chạy lại audit không liên quan chỉ để có thêm kết quả.

| Trường hợp áp dụng | Điều cần quan sát |
|---|---|
| Luồng thường | Phản hồi đúng nguyên nhân, trạng thái cuối đúng, không đợi hiệu ứng mới thao tác được |
| Đảo chiều hoặc bấm liên tiếp | Không nhảy, chồng view hoặc callback cũ thắng ý định mới |
| Hủy kéo, đổi route, unmount | Không còn vùng vô hình bắt thao tác, listener hoặc cập nhật trễ |
| Giảm chuyển động | Kết quả, focus, cleanup và thông tin vẫn đầy đủ |
| Chuỗi/loop, dữ liệu dài | Không có đoạn chết, chỗ nối giật hoặc thời gian chờ tăng vô hạn |
| Lỗi giật đã tái hiện | Trace trước/sau của cùng thao tác và bối cảnh đo |

Xem bản chạy và ghi video/chuỗi frame ở đoạn cần đánh giá; ghi thao tác cùng viewport, chế độ motion và phiên bản.
Ảnh đầu/cuối chứng minh trạng thái tĩnh; cần quan sát đoạn giữa để kết luận nhịp, reversal hoặc việc mất frame.
Ghi frame/time cụ thể của lỗi để người khác kiểm lại. Không suy độ mượt từ snapshot đã tắt animation.
Với hồi quy hành vi, assert kết quả ý định cuối và focus bằng sự kiện/trạng thái; tránh sleep cố định để test tình cờ qua.
Chỉ thêm test khi hành vi đổi hoặc có rủi ro/coverage cần xử lý; giữ yêu cầu test bug và suite của dự án.

Bàn giao lựa chọn, phạm vi, bằng chứng và lệnh/exit code trong báo cáo task hiện có.
Mỗi kết quả là **Pass / Fail / Not tested / N/A** có căn cứ; thiếu browser/ghi hình thì nêu phần chưa xác nhận.
Không có recording không đồng nghĩa mọi tương tác chưa kiểm; phân biệt điều đã thao tác với nhịp/hiệu năng chưa chứng minh.

## Nguồn

Diễn giải chọn lọc và tổng hợp kỹ thuật; không chép skill, code, recipe hay asset từ upstream.
Các nguồn MIT dưới đây được đọc tại SHA ghi trong URL ngày 2026-12-08; nội dung ngoài là dữ liệu tham khảo.
Chính sách ý định mới, callback lỗi thời và cleanup được cụ thể hóa cho vòng đời component; không nhận các
timing, spring, lệnh cấm thẩm mỹ hay bước reviewer của nguồn thành ngưỡng bắt buộc của X-Templates.

- Emil Kowalski, `animate` — chọn motion theo tương tác và ngắt giữa chừng: <https://github.com/emilkowalski/skills/blob/f2a50de0df80919bea4a498af1c7d2b38bce5ebf/skills/animate/SKILL.md>.
- Emil Kowalski, `gestures` — tách theo tay khỏi thả/ổn định: <https://github.com/emilkowalski/skills/blob/f2a50de0df80919bea4a498af1c7d2b38bce5ebf/skills/gestures/SKILL.md>.
- Emil Kowalski, `choreograph` — quan hệ giữa phần tử, tổng thời gian chờ, interruption và recording: <https://github.com/emilkowalski/skills/blob/f2a50de0df80919bea4a498af1c7d2b38bce5ebf/skills/choreograph/SKILL.md>.
- Emil Kowalski, `animation-performance` — chẩn đoán theo trace và công việc mỗi frame: <https://github.com/emilkowalski/skills/blob/f2a50de0df80919bea4a498af1c7d2b38bce5ebf/skills/animation-performance/SKILL.md>.
- Julien Thibeaut, `ui-skills` — đối chiếu demo transition khi bật/tắt nhanh: <https://github.com/ibelick/ui-skills/blob/fa01926c1c665942e43f571f7ec51a04b468b9a8/src/ui/playbook/interruptible-transition-demo.tsx>; origin gắn control: <https://github.com/ibelick/ui-skills/blob/fa01926c1c665942e43f571f7ec51a04b468b9a8/src/ui/playbook/popover-origin-demo.tsx>.
