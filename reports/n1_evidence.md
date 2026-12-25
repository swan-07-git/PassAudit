# Bằng chứng tiêu chí N1

Sinh bởi `scripts/n1_report.py` (seed cố định).

## 1. Khớp vét cạn: mọi chính sách với |Σ| ≤ 6, ℓ ≤ 7

- 278 phân hoạch của Σ thành lớp (Σ B(n), n=1..6), mọi tập lớp bắt buộc R, mọi ℓ ∈ [0,7]: **24064 so sánh, 0 sai khác** (3.4 s).
- Vét cạn liệt kê toàn bộ |Σ|^ℓ xâu (tối đa 6⁷ = 279 936 xâu mỗi phân hoạch).
- Phạm vi: chính sách chỉ gồm độ dài + lớp bắt buộc. Với max_run / xâu cấm, ô-tô-mát được đối chứng trên chính sách ngẫu nhiên cố định seed và bằng Hypothesis (xem tests/), không phải vét cạn mọi chính sách.

## 2. Kiểm định χ² tính đều của bộ sinh (chính sách ≤ 10⁴ mật khẩu)

Mỗi ô kỳ vọng ≥ 20 mẫu (n = 20·|L(P)|). H₀: mọi mật khẩu hợp lệ cùng xác suất. Mức ý nghĩa 0,001.

| Chính sách | \|L(P)\| | n mẫu | seed | χ² | bậc tự do | p-value | kết luận |
|---|---:|---:|---:|---:|---:|---:|---|
| lớp bắt buộc (Σ=5 ký tự, 3 lớp, ℓ=2..5) | 1944 | 38880 | 1 | 1975.6 | 1943 | 0.298 | không bác bỏ H₀ |
| lớp bắt buộc (Σ=5 ký tự, 3 lớp, ℓ=2..5) | 1944 | 38880 | 2 | 2027.0 | 1943 | 0.090 | không bác bỏ H₀ |
| lớp bắt buộc (Σ=5 ký tự, 3 lớp, ℓ=2..5) | 1944 | 38880 | 3 | 1887.7 | 1943 | 0.812 | không bác bỏ H₀ |
| giới hạn lặp r=1 (Σ=5, ℓ≤5) | 1602 | 32040 | 1 | 1526.7 | 1601 | 0.907 | không bác bỏ H₀ |
| giới hạn lặp r=1 (Σ=5, ℓ≤5) | 1602 | 32040 | 2 | 1691.1 | 1601 | 0.058 | không bác bỏ H₀ |
| giới hạn lặp r=1 (Σ=5, ℓ≤5) | 1602 | 32040 | 3 | 1675.6 | 1601 | 0.095 | không bác bỏ H₀ |
| lặp r=2 + cấm 'ab','B1' + casefold (Σ=6, ℓ=2..5) | 1915 | 38300 | 1 | 1933.3 | 1914 | 0.374 | không bác bỏ H₀ |
| lặp r=2 + cấm 'ab','B1' + casefold (Σ=6, ℓ=2..5) | 1915 | 38300 | 2 | 1988.0 | 1914 | 0.117 | không bác bỏ H₀ |
| lặp r=2 + cấm 'ab','B1' + casefold (Σ=6, ℓ=2..5) | 1915 | 38300 | 3 | 1915.7 | 1914 | 0.485 | không bác bỏ H₀ |
| lớp không bắt buộc, có xâu rỗng (Σ=2, ℓ≤3) | 15 | 300 | 1 | 17.2 | 14 | 0.246 | không bác bỏ H₀ |
| lớp không bắt buộc, có xâu rỗng (Σ=2, ℓ≤3) | 15 | 300 | 2 | 8.6 | 14 | 0.856 | không bác bỏ H₀ |
| lớp không bắt buộc, có xâu rỗng (Σ=2, ℓ≤3) | 15 | 300 | 3 | 8.4 | 14 | 0.867 | không bác bỏ H₀ |

Lưu ý: p-value lớn **không chứng minh** tính đều; tính đều là Định lý 6 (docs/proofs.md §3). χ² chỉ là kiểm tra thực nghiệm bổ sung.
Đối chứng âm (tests/test_sampler.py): bộ sinh chọn độ dài *đều* thay vì ∝ N(ℓ) bị χ² bác bỏ với p < 10⁻⁶.

## 3. Thời gian đếm với ℓ đến 128

| Chính sách | phương pháp | thời gian (trung vị 9 lần) |
|---|---|---:|
| 94 ký tự, 4 lớp bắt buộc, ℓ=1..128 | ie | 0.21 ms |
| như trên + max_run=2 | dfa | 3.12 ms |
| như trên + cấm 'admin','password' (casefold) | dfa | 132.24 ms |
