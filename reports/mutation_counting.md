# Kiểm thử đột biến (R3) — `passaudit/policy/counting.py`

Công cụ: mutmut 3.10.0 (`mutmut run --max-children 2`), cấu hình trong `pyproject.toml` → `[tool.mutmut]`.
Phạm vi: chỉ `counting.py` (mô-đun đếm bằng bù trừ + API đếm chung). Các mô-đun khác (`automaton`, `sampler`, …) **chưa** chạy đột biến.

| Lần chạy | Mutant | Diệt được | Còn sống | Timeout |
|---|---|---|---|---|
| 1 (126 test) | 262 | 222 | 38 | 2 |
| 2 (sau khi thêm test bịt khoảng trống) | 262 | 253 | 9 | 0 |
| 3 (sau khi ghim nguyên văn thông báo lỗi) | 262 | **257** | **5** | 0 |

Tỉ lệ diệt lần 3: 257/262 = **98,1 %**; nếu loại 3 mutant tương đương (bên dưới): 257/259 = 99,2 %.

## Năm mutant còn sống và lý do không diệt

| Mutant | Thay đổi | Đánh giá |
|---|---|---|
| `count_ie_naive_6` | `range(r + 1)` → `range(r + 2)` | **Tương đương**: với k = r + 1, `combinations(range(r), r+1)` rỗng, không thêm số hạng nào. |
| `ie_explain_13` | `range(len(req) + 1)` → `range(len(req) + 2)` | **Tương đương**, cùng lý do. |
| `ie_explain_1` | ngưỡng mặc định `max_subset_terms` 64 → 65 | **Tương đương**: 2^|R| là luỹ thừa của 2 nên `2^|R| > 64 ⇔ 2^|R| > 65`. |
| `count_policy_3` | mặc định `max_states` 200_000 → 200_001 | Không tương đương về hình thức, nhưng chỉ đổi hằng số mặc định thêm 1; test sẽ chỉ lặp lại hằng số đó. Không bịt. |
| `count_policy_4` | mặc định `max_work` 60_000_000 → 60_000_001 | Như trên. |

## Các khoảng trống thật đã bịt (từ lần 1 → 3)

- `ie_explain`: trước đây chỉ kiểm tổng; nay kiểm từng số hạng (tập J, dấu, phần bị bỏ, cơ sở, giá trị) ở cả nhánh liệt kê và nhánh nhóm theo tổng, ngưỡng nhóm đúng tại 2^|R| = 64.
- `count_policy`: `n_states`/`n_edges` được kiểm với cả `dfa` và `matpow`; biên ngân sách `max_work` (đúng bằng ngân sách thì chạy, thiếu 1 thì lỗi); `max_states` được chuyển tiếp xuống bộ biên dịch.
- Thông báo lỗi hiển thị cho người dùng được ghim nguyên văn.

Tái lập: `cd passaudit && rm -rf mutants && mutmut run --max-children 2 && mutmut results`.
