# T4 — Bộ lọc Bloom

Mã nguồn: `passaudit/bloom/`, bản TypeScript `ts/src/{murmur3,bloom}.ts`; số liệu đo: `reports/n3_bloom.md`.
Ký hiệu: mảng m bit, k hàm băm, n khoá.

## 1. Không có âm tính giả
Khi thêm x, đặt bit h_i(x) = 1 (i < k). Bit không bao giờ bị xoá. Truy vấn x đã thêm kiểm đúng k bit đó, đều bằng 1 ⇒ luôn trả “có”. ∎
(Đã kiểm thực nghiệm trên cả 10⁷ khoá: 0 âm tính giả.)

## 2. Tỉ lệ dương tính giả (FPR), giả thiết băm ngẫu nhiên lý tưởng
Coi kn vị trí là độc lập, đều trên m bit. Một bit cố định vẫn bằng 0 với xác suất **chính xác** (1 − 1/m)^{kn}.
Vì (1 − 1/m)^{m} → e^{−1}, xác suất này ≈ e^{−kn/m}. Một khoá chưa thêm bị báo “có” khi cả k bit của nó bằng 1, xấp xỉ (1 − e^{−kn/m})^k.

**Vì sao chỉ là xấp xỉ.** Các biến “bit j bằng 1” **không độc lập** (tổng số bit đã đặt bị chặn bởi kn), nên FPR đúng là E[(X/m)^k] với X = số bit đã đặt, không phải (E[X]/m)^k.
Theo Jensen (t ↦ t^k lồi), E[(X/m)^k] ≥ (E X/m)^k. `theory.exact_fpr_ideal` tính giá trị đúng này bằng quy hoạch động; bảng T4 trong `reports/n3_bloom.md` cho thấy chênh lệch nhỏ khi m lớn.
Ngoài ra, băm đôi (h₁ + i·h₂) mod m không phải băm lý tưởng: đo ở m = 2048 thấy FPR cao hơn lý thuyết khoảng 5–9 %; ở m ≈ 1,6·10⁸ sai lệch nằm trong khoảng tin cậy.

## 3. Chọn k
Đặt p = e^{−kn/m} ⇒ k = −(m/n) ln p và ln FPR = k ln(1 − p) = −(m/n) ln p · ln(1 − p). Biểu thức ln p·ln(1−p) đối xứng p ↔ 1 − p và đạt cực đại tại p = 1/2
(đạo hàm bằng 0 chỉ tại đó trên (0,1)), suy ra **k = (m/n) ln 2**, khi đó FPR = 2^{−k} ≈ 0,6185^{m/n}.

## 4. Cận dưới thông tin (vì sao không thể nhỏ hơn nhiều)
Cấu trúc trả lời tập S cỡ n từ vũ trụ U, không âm tính giả, FPR ≤ ε: mỗi trạng thái bộ nhớ chấp nhận tối đa khoảng ε|U| + n phần tử, nên chỉ “phục vụ” ≤ C(ε|U|+n, n) tập.
Để phủ C(|U|, n) tập cần ≥ log₂(C(|U|,n)/C(ε|U|+n, n)) ≈ n·log₂(1/ε) bit khi |U| ≫ n. Bloom tối ưu dùng m = n·log₂(1/ε)/ln 2 ≈ **1,44 lần** cận dưới.
Với ε = 2^{−11}: cận dưới 11 bit/khoá, Bloom 15,9 bit/khoá; ta dùng 16 bit/khoá ⇒ k = 11 và FPR ≈ 0,046 %.

## 5. Định dạng tệp và cỡ
`PABF`, header 32 byte, mảng bit LSB-first; m = 159 999 744, k = 11, n = 10⁷ ⇒ đúng 20 000 000 byte (= 20 MB thập phân). Băm: murmur3 x86 32 bit, hạt giống 0 và 0x9747b28c.
Mọi giá trị trung gian h₁ + i·h₂ < 2⁵³ nên JavaScript tính chính xác bằng `Number`.
