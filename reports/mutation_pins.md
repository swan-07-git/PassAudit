# Kiểm thử đột biến (R3) — `passaudit/pins/{patterns,pin}.py`

Công cụ: mutmut 3.10.0:
`scripts/run_mutation.sh pins passaudit/pins/patterns.py,passaudit/pins/pin.py tests/test_pins_patterns.py,tests/test_pins_pin.py,tests/test_pins_exact.py`.

| Lần chạy | Mutant | Diệt | Còn sống |
|---|---:|---:|---:|
| 1 (test ban đầu) | 376 | 324 | 52 |
| 2 (thêm `test_pins_exact.py`) | 376 | **355** | **21** |

Tỉ lệ diệt lần 2: **94,4 %**. Mutant còn sống theo hàm: `date_pins_4` 5 (ngày/tháng ngoài miền bị `date()` từ chối nên không đổi kết quả), `between`/`valid_step`/`enumerate_patterns`
(điểm giữa chỉ có thể là 1, 3, 4, 5, 7 nên `s < 0` và `s <= 0` tương đương), `count_patterns_dp`/`total_patterns`/`patterns_by_start` (độ dài 10 cho 0 mẫu),
`pin_policy` 2 (đổi tên hiển thị của lớp ký tự). Chưa phân loại từng mutant nên không tuyên bố tỉ lệ sau khi loại mutant tương đương.
