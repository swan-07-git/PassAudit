# T5 — Mô hình Markov và ước lượng Monte Carlo

Mã nguồn: `passaudit/markov/`; bản trình duyệt `ts/src/markov.ts`; định dạng: `MARKOV_FORMAT.md`; số liệu: `reports/n2_evidence.md`.

## 1. Mô hình
Σ = 95 ký tự ASCII in được, thêm ký hiệu kết thúc $ (|A| = 96). p(x) = Π_{t=1}^{L+1} P(c_t | c_{t−n..t−1}), c_{L+1} = $, ngữ cảnh đầu đệm $.
Làm trơn Witten–Bell nội suy: P_{−1} = 1/|A|; P_j(c) = (C_j(h,c) + T_j(h)·P_{j−1}(c)) / (C_j(h) + T_j(h)), với T = số ký tự khác nhau đã thấy sau h; nếu C_j(h) = 0 thì P_j = P_{j−1}.

**Định lý 1 (chuẩn hoá).** Σ_c P_j(c) = 1. *Chứng minh* quy nạp theo j: Σ_c (C(h,c) + T·P_{j−1}(c)) = C(h) + T·1. ∎ Vì có lớp nền đều nên mọi ký tự có xác suất > 0.
Do $ có xác suất dương ở mọi ngữ cảnh, chuỗi kết thúc hầu chắc chắn, nên Σ_x p(x) = 1 trên mọi xâu hữu hạn.

## 2. Số lần đoán và ước lượng
Kẻ tấn công thử theo p giảm dần: G(x) = #{y : p(y) > p(x)}. Liệt kê G trực tiếp là bất khả thi; lấy Y₁..Y_N độc lập ~ p và đặt
Ĝ(x) = (1/N) Σ_i 1{p(Y_i) > p(x)} / p(Y_i).

**Định lý 2 (không chệch).** E[Ĝ(x)] = G(x). *Chứng minh.* E[1{p(Y)>p(x)}/p(Y)] = Σ_y p(y)·1{p(y)>p(x)}/p(y) = Σ_y 1{p(y)>p(x)} = G(x). Tuyến tính cho trung bình N số hạng. ∎

**Phương sai.** Z = 1{p(Y)>p(x)}/p(Y): E[Z²] = Σ_{y: p(y)>p(x)} 1/p(y), nên Var Ĝ = (E[Z²] − G²)/N. Vì p(y) > p(x) nên 1/p(y) < 1/p(x) ⇒ E[Z²] ≤ G/p(x),
suy ra sai số tương đối chuẩn ≤ √((1/(G·p(x)) − 1)/N). Sai số giảm theo 1/√N. Trong mã, độ lệch mẫu cho khoảng tin cậy 95 % (CLT).
Đo trên 2·10⁶ mẫu: nửa bề rộng CI tương đối trung vị ≈ 0,5–0,6 % (`reports/n2_evidence.md`).

**Giới hạn độ dài.** Mẫu dài hơn 64 ký tự đóng góp 0, nên Ĝ không chệch cho G₆₄(x) (chỉ đếm xâu dài ≤ 64).

## 3. Kiểm chứng
`tests/test_markov_core.py`: trên mô hình nhỏ liệt kê được toàn bộ, trung bình Ĝ qua nhiều hạt giống khớp G chính xác; khoảng tin cậy phủ ≥ 88 % (mục tiêu danh nghĩa 95 %, mẫu thử ít);
huấn luyện numpy trùng huấn luyện thuần Python.

## 4. Trong trình duyệt
Mô hình bậc 2 (huấn luyện trên 14 329 011 mật khẩu rockyou hợp lệ) lưu dạng chi phí nguyên c = round(−256·log₂P); bảng xếp hạng (chi phí → log₁₀Ĝ) nội suy tuyến tính,
chặn trên bởi 2^{chi phí/256}. Sai số do làm tròn chi phí ≤ (L+1)/512 bit.
