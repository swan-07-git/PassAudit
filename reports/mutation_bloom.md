# Kiểm thử đột biến (R3) — `passaudit/bloom/{filter,theory}.py`

Công cụ: mutmut 3.10.0, chạy trong bản sao repo bằng
`scripts/run_mutation.sh bloom passaudit/bloom/filter.py,passaudit/bloom/theory.py tests/test_bloom_core.py,tests/test_bloom_boundaries.py`.

| Lần chạy | Mutant | Diệt | Còn sống | Không có test |
|---|---:|---:|---:|---:|
| 1 (chỉ `test_bloom_core.py`) | 317 | 227 | 75 | 15 |
| 2 (thêm test biên và giá trị chính xác) | 317 | 286 | 31 | 0 |
| 3 (thêm ca k = 1, m = 1) | 317 | **291** | **26** | 0 |

Tỉ lệ diệt lần 3: **91,8 %**. Mutant còn sống theo hàm: `from_bytes` 7, `__init__` 7, `wilson_interval` 4, `exact_fpr_ideal` 3, `optimal_k` 2, `positions` 1, `popcount` 1, `key_of` 1.
Đã xem một phần: nhiều mutant chỉ đổi nội dung thông báo lỗi (hoa/thường, thêm tiền tố) hoặc đổi biên không đổi hành vi quan sát được
(ví dụ `murmur3(key, SEED1)` → mặc định seed 0 = SEED1). Chúng **chưa** được phân loại từng cái, nên không tuyên bố tỉ lệ sau khi loại mutant tương đương.
