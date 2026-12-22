---
name: ui-motion
description: Thiết kế và sửa chuyển động tương tác có thể bị gián đoạn. Dùng khi thêm hoặc tinh chỉnh animation, transition, choreography, gesture/kéo thả, drawer/menu đóng mở, khi UI giật, nhảy trạng thái hoặc lỗi lúc bấm nhanh và đổi hướng giữa chừng; hoặc gọi /ui-motion. Xử lý vòng đời, hủy, mở lại, reduced motion và bằng chứng chuyển động. Bố cục/định hướng tổng thể thuộc ui-design; kiểm giao diện tổng thể thuộc ui-verify.
argument-hint: "<tương tác hoặc lỗi chuyển động>"
---

# /ui-motion — chuyển động theo trạng thái và ý định mới nhất

`<FW>` = `.xtemplates/framework` ở dự án đích, `framework` ở repo khung.
Đọc `<FW>/06-design-ux/interaction-motion-workflow.md` khi có chuỗi nhiều phần,
gesture, lỗi gián đoạn hoặc chưa rõ nguyên nhân giật; sửa nhỏ dùng các bước dưới đây.
Yêu cầu và ngưỡng giữ ở module gốc, blueprint và cổng hiện hành của dự án.

## 1. Xác định việc chuyển động phải giải quyết

1. Đọc tương tác, trạng thái, component, token chuyển động và thư viện/phiên bản hiện có.
   Tái hiện lỗi nếu có; xác định thiết bị, cách nhập và tần suất sử dụng của luồng.
2. Ghi mục đích quan sát được như giúp nhận ra nguồn mở panel, kết quả sắp xếp hoặc trạng thái chờ.
   Nếu chuyển động không giúp tác vụ, giảm hoặc bỏ; giữ phản hồi cần thiết bằng trạng thái tĩnh.
   Không áp một easing, duration hay quy tắc thẩm mỹ cho mọi màn hình.

## 2. Chốt hành vi trước khi chỉnh đường cong

3. Trong hồ sơ task hiện có, ghi trạng thái đầu/cuối, sự kiện, phần tử liên quan,
   điều xảy ra khi bị ngắt, cách hủy/mở lại và kết quả khi giảm chuyển động.
   Tách trạng thái nghiệp vụ khỏi tiến độ vẽ; kết quả thao tác không phụ thuộc bộ hẹn giờ animation.
4. Chọn cách xử lý ý định mới khi đang chạy — đổi đích, hủy hoặc xếp hàng khi nghiệp vụ cần.
   Mở lại lúc đang thoát phải lấy trạng thái đang hiển thị; callback cũ không được gỡ UI mới.
5. Giữ hợp đồng bàn phím, focus, nhãn và trạng thái trợ năng của component đang dùng.
   Phần đang thoát không được để lại vùng bấm/focus vô hình; không chờ hiệu ứng mới phản hồi thao tác.

## 3. Thực thi trong hệ thống sẵn có

6. Tái dùng token và primitive hiện có; dùng cơ chế nhỏ nhất đủ biểu diễn hành vi.
   Đối chiếu `<FW>/06-design-ux/motion-and-visual-quality.md`; không tự thêm dependency.
7. Với gesture, tách theo ngón tay/con trỏ khỏi giai đoạn thả rồi ổn định; xử lý hủy và xung đột cuộn.
   Các phần cùng phản hồi một thao tác lấy tiến độ chung; hạn chế render lại ứng dụng mỗi khung hình.
   Giới hạn tổng thời gian chờ của chuỗi; danh sách dài không nhân delay theo mọi phần tử.
8. Dọn listener/timer/animation khi unmount hoặc đổi route; vô hiệu hóa completion đã lỗi thời.
   Kiểm đường chạy khi thời lượng bằng không, phần tử bị tháo hoặc chạy lại trước khi kết thúc.
9. Khi giật, ghi trace để phân biệt layout, paint, main thread và render lại; sửa nguyên nhân đã thấy.
   Không coi `transform` là chứng minh hiệu năng, không rải `will-change` hoặc đổi thư viện khi chưa đo.

## 4. Kiểm lúc đang chuyển, cùng luồng thật

10. Dùng `/ui-verify` cho ma trận hiện hành; thêm ca liên quan đến thay đổi như bấm nhanh,
    đảo chiều, đóng rồi mở lại, hủy kéo hoặc rời trang lúc đang chạy. Kiểm ý định cuối và tương tác còn dùng được.
    Kiểm chế độ bình thường và giảm chuyển động; giữ ngữ nghĩa, focus và kết quả ở cả hai.
11. Quan sát bản chạy; ghi video hoặc chuỗi frame khi cần chứng minh nhịp, gián đoạn, giật hay seam của loop.
    Ảnh đầu/cuối chỉ chứng minh bố cục tĩnh. Không quay được thì ghi phần thời gian chưa xác nhận.
    Không có app/browser thì ghi **Not tested**, không suy chất lượng chuyển động từ mã.
12. Tái dùng test và bằng chứng còn hợp lệ; thêm ca hồi quy cho lỗi hành vi có thật theo yêu cầu dự án.
    Giữ suite/cổng hiện có, không thêm reviewer mặc định hoặc audit trùng để hoàn thành skill.

## 5. Bàn giao

- Ghi mục đích, lựa chọn timing/token, vòng đời và cách xử lý gián đoạn đã áp dụng.
- Gắn kết quả **Pass / Fail / Not tested / N/A** với thao tác, môi trường, video/frame/trace tương ứng.
- Liệt kê kiểm đã chạy cùng exit code, giới hạn bằng chứng và phần còn cần xử lý trong báo cáo task.
