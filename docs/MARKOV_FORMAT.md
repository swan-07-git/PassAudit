# Định dạng mô hình Markov cho trình duyệt

* `markov_model.bin`: 96³ số uint16 little-endian. Phần tử tại (ctx·96 + c) là round(−log₂P(c | ctx)·256) (tối đa 65535), với ctx = idx(c_{t−1}) + 96·idx(c_{t−2}); vị trí thiếu lịch sử dùng idx = 95 ($).
* `markov_rank_table.json`: `costs[]` (tăng dần), `log10_guesses[]` cùng độ dài, `model` {order: 2, alphabet, A: 96, end_index: 95, unknown_cost: 4096}.
* Chi phí mật khẩu = Σ chi phí ký tự + chi phí kết thúc. Ký tự ngoài bảng chữ cái: cộng `unknown_cost` và đặt lại ngữ cảnh.
* Số đoán: nội suy tuyến tính log₁₀ giữa hai mốc; nhỏ hơn mốc đầu → giá trị đầu; lớn hơn mốc cuối → giá trị cuối + Δcost·log₁₀2/256; rồi chặn bởi cost·log₁₀2/256 và ≥ 0.
Ca kiểm thử chung Python/TypeScript: `tests/fixtures/markov_cases.json`.
