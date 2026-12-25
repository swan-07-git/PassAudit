# N3 — Bộ lọc Bloom (kết quả đo thật)

Sinh bởi `scripts/n3_report.py` (seed cố định). Thời gian chỉ tham khảo (đo khi máy có thể bận).

## Kích thước và âm tính giả

| Chỉ tiêu | Kết quả | Ngưỡng |
|---|---|---|
| Số mật khẩu đã lộ nạp (duy nhất) | 10,000,000 | ≥ 10 000 000 |
| Kích thước tệp | 20,000,000 byte | ≤ 20 000 000 byte |
| m (bit), k | 159,999,744; 11 (16.000 bit/phần tử) | — |
| Tỉ lệ bit bằng 1 (đo / lý thuyết 1−e^(−kn/m)) | 0.49715 / 0.49717 | — |
| Âm tính giả trên cả 10,000,000 phần tử đã nạp | **0** | 0 (chứng minh T4) |

## Tỉ lệ dương tính giả (FPR)

| Tập âm tính | Số truy vấn | Dương tính giả | FPR đo | CI 95 % (Wilson) | Lý thuyết xấp xỉ | Trong CI? |
|---|---|---|---|---|---|---|
| 10^6 xâu ngẫu nhiên 12–20 ký tự ASCII (seed 20261223) | 1,000,000 | 456 | 0.000456 | [0.000416; 0.000500] | 0.000459 | có |
| 10^6 mật khẩu rockyou THẬT chưa nạp (ngay sau mốc 10^7) | 1,000,000 | 445 | 0.000445 | [0.000406; 0.000488] | 0.000459 | có |

Truy vấn đơn (Python thuần, tham khảo): trung vị 5.9 µs, p99 11.7 µs. Độ trễ trong trình duyệt (mục tiêu < 50 ms/lần gõ) được đo riêng ở bước nghiệm thu giao diện.

## Thí nghiệm T4 trên bộ lọc nhỏ (m = 2048, n = 200; 30 bộ lọc độc lập × 20 000 truy vấn mỗi k)

| k | bit 0: đo | bit 0: (1−1/m)^kn | FPR đo | CI 95 % | xấp xỉ (1−e^(−kn/m))^k | chính xác (băm lý tưởng) |
|---|---|---|---|---|---|---|
| 1 | 0.90687 | 0.90694 | 0.09301 | [0.09228; 0.09375] | 0.09304 | 0.09306 |
| 2 | 0.82243 | 0.82254 | 0.03168 | [0.03124; 0.03212] | 0.03148 | 0.03150 |
| 4 | 0.67633 | 0.67657 | 0.01154 | [0.01127; 0.01181] | 0.01093 | 0.01095 |
| 7 | 0.50438 | 0.50472 | 0.00797 | [0.00775; 0.00820] | 0.00730 | 0.00733 |
| 10 | 0.37604 | 0.37651 | 0.01003 | [0.00978; 0.01029] | 0.00886 | 0.00893 |
| 14 | 0.25565 | 0.25474 | 0.01817 | [0.01784; 0.01851] | 0.01628 | 0.01644 |

k tối ưu theo công thức: k = round((m/n)·ln 2) = 7 (m/n = 10.24).
