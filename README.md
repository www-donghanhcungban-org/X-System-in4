# X System Info

Phần mềm xem thông tin hệ thống cho Windows (CPU, bộ nhớ, ổ đĩa, mạng, card đồ họa, hệ thống), giao diện tối, các ô tổng quan nằm ngang phía dưới, cập nhật mỗi giây.

- Chạy: `dist/XSystemInfo.exe` (một tệp, không cần cài; dùng Edge/Chrome có sẵn để mở cửa sổ riêng, đóng cửa sổ là tự thoát).
- Build lại (cần Go): `cd app && GOOS=windows GOARCH=amd64 CGO_ENABLED=0 go build -trimpath -ldflags "-s -w -H windowsgui" -o ../dist/XSystemInfo.exe .`
- Khung quy trình: X-Templates (`.xtemplates/`, `AGENTS.md`, `xt.yaml`).
