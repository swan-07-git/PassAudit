# T2 — Ô-tô-mát tích và tối thiểu hoá Hopcroft

Sinh bởi `scripts/report_automata.py`.

| Chính sách | trạng thái trước | sau Hopcroft | = Moore? | số đếm khớp `count_policy`? | Hopcroft (ms) |
|---|---:|---:|---|---|---:|
| 3 lớp bắt buộc, ℓ 4..8 | 8 | 8 | có | có (598,215,360,000) | 0.2 |
| + lặp ≤ 2 | 241 | 241 | có | có (594,977,484,000) | 10.5 |
| + cấm 'ab' | 241 | 241 | có | có (590,675,543,800) | 4.3 |
| + cấm 'abc','cab','123' | 253 | 253 | có | có (594,649,169,860) | 4.6 |
| cấm 'aa','aab','ab' (mẫu lồng nhau), không lớp bắt buộc | 2 | 2 | có | có (2,376) | 0.0 |
| cấm 'ac','bc' (hai tiền tố tương đương ⇒ gộp được) | 3 | 2 | có | có (31,518) | 0.0 |
| cấm 'aax','bbx','ccx' | 7 | 7 | có | có (936,499) | 0.0 |

Nhận xét trung thực: với các chính sách có lớp bắt buộc + giới hạn lặp, ô-tô-mát tích sinh bởi bộ biên dịch đã tối thiểu
(mỗi ký tự cuối khác nhau cho một tương lai khác nhau), nên Hopcroft không giảm thêm; việc gộp chỉ xảy ra khi có các tiền tố
cấm tương đương nhau (hai dòng cuối).
