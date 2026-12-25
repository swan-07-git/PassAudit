# Tính đúng của quy hoạch động chọn đường phủ (F3)

Cho các mẫu (i, j, g) và giá vét cạn b mỗi ký tự. Cần min_{phủ} [ l!·Πg + D^{l−1} ], D = 10⁴.
Với l cố định, l! và D^{l−1} là hằng số, nên chỉ cần min Πg (tức min Σ log g) trên các phủ dùng đúng l đoạn.

Gọi opt(k,l) = min Σ log g của phủ [0,k) bằng đúng l đoạn; bfv(k,l) = như trên nhưng đoạn cuối là vét cạn.
* bfv(k,l) = min(opt(k−1,l−1) + log b, bfv(k−1,l) + log b) — mở đoạn mới hoặc kéo dài đoạn vét cạn.
* opt(k,l) = min(bfv(k,l), min_{mẫu kết thúc tại k−1} opt(i,l−1) + log g).

**Chứng minh** (quy nạp theo k): đoạn cuối của một phủ tối ưu hoặc là một mẫu (i, k−1) — phần còn lại phải là phủ tối ưu của [0,i) với l−1 đoạn (đổi phần đó bằng phủ tốt hơn sẽ giảm tổng);
hoặc là vét cạn dài ≥ 1, tách thành “mở mới” hay “kéo dài”. Hai trường hợp vét trọn mọi phủ. Cuối cùng lấy min theo l của l!·e^{opt(n,l)} + D^{l−1}. ∎
(Đoạn vét cạn kề nhau luôn gộp được, nên chỉ cần một trạng thái kéo dài.)

**Độ phức tạp** O((n + |mẫu|)·LMAX). **Kiểm chứng:** `tests/test_audit_core.py` so DP với vét cạn mọi phủ trên 300 bộ ngẫu nhiên, kèm đối chứng âm; bản TS trùng Python trên 401 ca.
