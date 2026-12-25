# Đặc tả bộ chấm mật khẩu (F3)

Bản tham chiếu `passaudit/audit/engine.py`; bản TypeScript `ts/src/audit.ts` phải trùng trên `tests/fixtures/audit_cases.json`.

1. Chuẩn hoá NFC, làm việc trên dãy code point x[0..n).
2. **Mẫu ứng viên** (i..j bao gồm hai đầu), số đoán g tính bằng log₁₀:
   * `dictionary`: mọi lần khớp (Aho–Corasick, gập hoa/thường, độ dài ≥ 3) với 3 từ điển: mật khẩu phổ biến (hạng = số dòng), tiếng Anh, âm tiết tiếng Việt (kèm dạng bỏ dấu). g = hạng × hệ số hoa.
     Hệ số hoa: 1 nếu không có chữ hoa; 2 nếu chỉ chữ đầu hoa hoặc toàn hoa; còn lại max(2, Σ_{i=1}^{min(U,L)} C(U+L, i)).
   * `leet`: như trên sau khi đảo thay thế (hai bảng A, B khác nhau ở `1 ! |` → i hoặc l); g nhân thêm 2^{số ký tự thay}; chỉ giữ khớp có ≥ 1 thay thế.
   * `keyboard`: đường đi liền kề QWERTY dài ≥ 3 (cùng hàng cách 1 phím, hàng kề lệch < 1 phím); g = Σ_{L=2}^{len} Σ_{t=1}^{min(turns,L−1)} C(L−1,t−1)·S·d^t với S = số phím, d = bậc trung bình; nhân hệ số shift.
   * `date`: ddmmyy(yy), mmddyy(yy), yymmdd, yyyymmdd, dạng có dấu ngăn `- / . _ ␣`, và năm đơn 1900–2099. g = 365·max(|năm−2026|, 20) (×4 nếu có dấu ngăn); năm đơn: max(|năm−2026|, 20).
   * `repeat`: đơn vị u ngắn nhất lặp k ≥ 2 lần, độ dài ≥ 3; g = card(u)^{|u|}·k.
   * `sequence`: ký tự chữ-số ASCII liên tiếp bước cố định |δ| ≤ 5, dài ≥ 3; g = base·len (base = 4 nếu bắt đầu a A z Z 0 1 9; 10 nếu chữ số khác; 26 còn lại; ×2 nếu giảm).
3. **Đường phủ.** Chọn dãy mẫu/đoạn vét cạn (mỗi ký tự vét cạn giá card = tổng cỡ lớp ký tự xuất hiện trong x: 26/26/10/33/100) phủ đúng [0,n), tối thiểu hoá
   T = l!·Π g + 10^{4(l−1)}, l ≤ 16 là số đoạn. Quy hoạch động theo (vị trí, l); `bfv` theo dõi đoạn vét cạn đang kéo dài.
4. **Điểm** theo log₁₀T: <3 → 0, <6 → 1, <8 → 2, <10 → 3, còn lại 4. Cảnh báo: `top100_password`, `common_password`, tên loại mẫu, `short` (<8), `digits_only`.

**Giới hạn.** Công thức theo tinh thần zxcvbn nhưng là định nghĩa riêng; số hạng 10^{4(l−1)} khiến mật khẩu ghép 3 mẫu rẻ vẫn đạt ≥ 10⁸. Vì vậy giao diện hiển thị kèm thời gian dò và ước lượng Markov.
