# Kiểm thử đột biến (R3) — automata, audit, markov

Công cụ: mutmut 3.10.0, `--max-children 2`, `mutate_only_covered_lines = true`, ngày 26/12/2026.
Bộ test dùng để diệt: test_automata_core.py, test_audit_core.py, test_markov_core.py, test_stats.py.

| Mô-đun | Tổng | Bị test phát hiện | Còn sống | Quá thời gian | Không có test | Tỉ lệ phát hiện |
|---|--:|--:|--:|--:|--:|--:|
| audit/engine.py | 1550 | 1071 | 422 | 12 | 45 | 69,1 % |
| automata/aho_corasick.py | 223 | 198 | 19 | 6 | 0 | 88,8 % |
| automata/hopcroft.py | 316 | 255 | 55 | 6 | 0 | 80,7 % |
| markov/model.py | 497 | 428 | 69 | 0 | 0 | 86,1 % |
| markov/montecarlo.py | 102 | 77 | 25 | 0 | 0 | 75,5 % |
| markov/stats.py | 124 | 96 | 28 | 0 | 0 | 77,4 % |

Tỉ lệ không tính các ca quá thời gian là phát hiện. Các đột biến còn sống chưa được phân tích từng ca;
`audit/engine.py` là phần cần bổ sung test nhiều nhất.

Tái lập: đặt `source_paths` của `[tool.mutmut]` thành ba thư mục trên, chọn bốn tệp test ở trên rồi chạy `mutmut run`.
