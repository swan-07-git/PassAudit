# F4 — Cụm mật khẩu tiếng Việt và lấy mẫu loại bỏ

Mã nguồn: `passaudit/passphrase/`, `ts/src/passphrase.ts`. Bộ sinh theo số đếm trên ô-tô-mát (T3) được chứng minh ở `docs/proofs.md` §3.

## 1. Entropy của cụm từ
Danh sách W gồm đúng 4096 = 2¹² âm tiết **khác nhau**. Chọn đều, độc lập n âm tiết ⇒ mỗi dãy có xác suất 2^{−12n} ⇒ entropy 12n bit (n = 5: 60 bit).
Với dấu ngăn cố định và các âm tiết không chứa dấu ngăn, ánh xạ dãy → xâu là đơn ánh nên entropy không đổi.
Thêm một chữ số ngẫu nhiên ở một trong n+1 vị trí: cộng log₂10 + log₂(n+1) bit (chữ số không phải âm tiết nên vẫn đơn ánh).
**Bỏ dấu** làm nhiều âm tiết trùng nhau (4096 → 1220 dạng), phân phối không còn đều: entropy đúng là n·H₁ (H₁ = entropy Shannon của dạng không dấu, ≈ 9,84 bit ⇒ 5 từ ≈ 49,2 bit);
min-entropy mỗi âm tiết 7,6 bit. Giao diện hiển thị giá trị đã tính đúng này.

**Không chệch.** Trình duyệt lấy số 32 bit từ `crypto.getRandomValues` và loại giá trị ≥ ⌊2³²/N⌋·N trước khi lấy phần dư, nên mỗi kết quả 0..N−1 có đúng ⌊2³²/N⌋ tiền ảnh. ∎

## 2. Mật khẩu ngẫu nhiên đều bằng lấy mẫu loại bỏ
Chọn đều y ∈ Σ^ℓ, nhận nếu y ∈ L (đủ các lớp bắt buộc). Với x ∈ L: P(nhận x) = |Σ|^{−ℓ}, không phụ thuộc x ⇒ có điều kiện đã nhận, phân phối đều trên L. ∎
Số lần thử là biến hình học với p = |L|/|Σ|^ℓ, kỳ vọng 1/p. Với 4 lớp (26, 26, 10, 32; |Σ| = 94), tính từ công thức bù trừ:

| ℓ | p chấp nhận | số lần thử kỳ vọng |
|---:|---:|---:|
| 4 | 0,0665 | 15,04 |
| 8 | 0,4606 | 2,17 |
| 12 | 0,6998 | 1,43 |
| 16 | 0,8231 | 1,21 |

So với lấy mẫu theo số đếm (luôn 1 lần nhưng cần bảng đếm trên ô-tô-mát): loại bỏ rẻ khi p lớn, tốn khi ràng buộc chặt.
