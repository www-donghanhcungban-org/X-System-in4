# X System Info

Phần mềm xem thông tin hệ thống cho Windows (CPU, bộ nhớ, ổ đĩa, mạng, card đồ họa, hệ thống), giao diện tối, các ô tổng quan nằm ngang phía dưới, cập nhật mỗi giây.

- **Ngôn ngữ:** Rust thuần, giao diện đồ họa gốc `egui` (OpenGL). Không Electron, không WebView2.
- **Chạy:** `dist/XSystemInfo.exe` — một tệp, không cần cài. Cửa sổ không viền, không thanh tiêu đề, không nút: chỉ có vùng thông tin. Kéo ở bất kỳ chỗ trống nào để di chuyển, kéo mép cửa sổ để đổi cỡ, nhấp đôi để phóng to/khôi phục, **chuột phải** để mở menu (thu gọn, ghim trên cùng, thu nhỏ, phóng to, đóng). Bấm một ô phía dưới để xem chi tiết.
- **Tự thích ứng kích thước:** rộng thì hai cột; hẹp thì xếp dọc có cuộn; thấp hoặc rất hẹp thì chỉ còn lưới ô thông tin; cỡ nhỏ nhất chỉ còn các con số.
- **Build lại (cần Rust + `mingw-w64`):**
  ```bash
  rustup target add x86_64-pc-windows-gnu
  cd app && cargo build --release --target x86_64-pc-windows-gnu
  ```
- **Thử ở máy khác Windows:** `cargo run --release`; `--json` in một mẫu số liệu.
- Khung quy trình: X-Templates (`.xtemplates/`, `AGENTS.md`, `xt.yaml`).
