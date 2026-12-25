# T6 — Đếm mẫu mở khóa Android 3×3 (và PIN)

Mã nguồn: `passaudit/pins/`, `ts/src/patterns.ts`; kiểm thử `tests/test_pins_*.py`.

**Mô hình.** Điểm 0..8. Mẫu độ dài ℓ là dãy điểm phân biệt (p₁..p_ℓ) sao cho mỗi bước a→b, nếu đoạn ab đi qua điểm nguyên s ở giữa (tính từ toạ độ: ước chung lớn nhất của độ lệch hàng và cột bằng 2)
thì s đã xuất hiện trước đó. Có đúng 8 cặp không thứ tự bị ràng buộc.

**Quy hoạch động.** f(ℓ, S, v) = số mẫu dài ℓ dùng tập S và kết thúc ở v. f(1,{v},v) = 1; f(ℓ+1, S∪{b}, b) = Σ_v f(ℓ,S,v)·[b ∉ S và (s(v,b) không tồn tại hoặc s ∈ S)].

**Định lý.** Σ_{|S|=ℓ, v∈S} f(ℓ,S,v) = số mẫu độ dài ℓ. *Chứng minh* quy nạp theo ℓ: mỗi mẫu dài ℓ+1 tách duy nhất thành (mẫu dài ℓ, điểm cuối b); tính hợp lệ của bước cuối chỉ phụ thuộc
tập S đã dùng và điểm cuối v của mẫu trước, đúng là trạng thái DP (quy tắc cộng và quy tắc nhân). ∎

**Độ phức tạp.** ≤ 9·2⁹ = 4608 trạng thái, mỗi trạng thái 9 bước: hằng số nhỏ, so với vét cạn 985 824 dãy.

**Kiểm chứng.** DP = DFS liệt kê từng mẫu (mọi độ dài 1..9) = số trong tài liệu: 1624, 7152, 26016, 72912, 140704, 140704; tổng 4–9 = **389 112**.

**PIN.** PIN là chính sách một lớp 10 chữ số: 10^ℓ; với “không quá r chữ số giống liên tiếp” và chuỗi cấm, đếm trên ô-tô-mát tích (xem `docs/proofs.md` §2).
