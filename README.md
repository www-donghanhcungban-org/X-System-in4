# X System Info

Phần mềm xem thông tin hệ thống cho Windows (CPU, bộ nhớ, ổ đĩa, mạng, card đồ họa, hệ thống), giao diện tối, các ô tổng quan nằm ngang phía dưới, cập nhật mỗi giây.

- **Ngôn ngữ:** Rust thuần, giao diện đồ họa gốc `egui` (OpenGL). Không Electron, không WebView2.
- **Chạy:** `dist/XSystemInfo.exe` — một tệp, không cần cài. Cửa sổ không thanh tiêu đề: kéo bằng thanh phía trên, kéo viền để đổi cỡ; nút ghim / thu gọn / thu nhỏ / phóng to / đóng. Thu gọn (hoặc kéo cửa sổ thấp) chỉ còn hàng ô thông tin.
- **Build lại (cần Rust + `mingw-w64`):**
  ```bash
  rustup target add x86_64-pc-windows-gnu
  cd app && cargo build --release --target x86_64-pc-windows-gnu
  ```
- **Thử ở máy khác Windows:** `cargo run --release`; `--json` in một mẫu số liệu.
- Khung quy trình: X-Templates (`.xtemplates/`, `AGENTS.md`, `xt.yaml`).
