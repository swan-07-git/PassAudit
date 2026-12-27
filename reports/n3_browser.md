# N3 — đo trong trình duyệt thật (Chromium + Playwright)

Sinh bởi `scripts/n3_browser.py`. Máy đo: Linux-6.18.44-fc-v5705-x86_64-with-glibc2.39, Python 3.13.18. Số liệu là đo thật, chạy lại để kiểm.

## Trang web (`/audit/`)

* 288 lần gõ (6 mật khẩu, dài đến 128 ký tự), Bloom 10⁷ đã nạp.
* Thời gian xử lý đồng bộ mỗi lần gõ: trung vị 0.7 ms, p95 1.0 ms, p99 1.71 ms, lớn nhất 2.6 ms (ngưỡng < 50 ms).
* Đến khi khung hình kế tiếp được vẽ (2 lần requestAnimationFrame): trung vị 23.8 ms, p99 32.9 ms, lớn nhất 33.1 ms (bị chặn dưới bởi tần số làm tươi ≈ 16,7 ms/khung).
* Yêu cầu mạng trong lúc gõ: **0**. Tổng yêu cầu cả phiên: 13, tất cả GET tới 127.0.0.1:8765; yêu cầu không phải GET: 0; WebSocket: 0.
* Số yêu cầu có chứa mật khẩu (thô, URL-encode, base64, hex) trong URL/thân/tiêu đề: **0**.

## Tiện ích mở rộng (Chromium thật, nạp bằng `--load-extension`)

* 91 lần gõ trong popup; vòng tin nhắn tới service worker + vẽ: trung vị 31.5 ms, p99 31.8 ms, lớn nhất 31.8 ms (đã gồm ≈ 2 khung hình chờ vẽ).
* Khởi động nguội (tắt service worker rồi đo lần chấm đầu, gồm cả thời gian Chrome đánh thức), 60 lần: trung vị 35.7 ms, IQR 2.55 ms, p95 39.5 ms, lớn nhất 42.8 ms — đạt ngưỡng < 50 ms trên máy đo này.
* Đối chiếu kết quả nguội với bản Python trên 20 mật khẩu (9 đã lộ): 0 sai khác.
* Content script hiện huy hiệu khi gõ vào ô mật khẩu của trang thử: True.
* Yêu cầu mạng ngoài `chrome-extension://` trong lúc gõ: **0**; yêu cầu chứa mật khẩu: **0**.
* Manifest: permissions = [], host_permissions = None; CSP trang tiện ích: `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'`.
* Ghi chú: Chromium bản đầy đủ có thể tự kết nối dịch vụ của Google (đồng bộ/tài khoản); đó là hành vi của trình duyệt, không phải của tiện ích, và không đi qua trang/popup/service worker của tiện ích. Trình theo dõi của Playwright chỉ thấy các yêu cầu của trang và tiện ích.
