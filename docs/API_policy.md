# Hợp đồng API — `/api/policy/*` (R2)

Router: `passaudit.api.policy_routes.router`. Ghép vào API chung của nhóm:

```python
from passaudit.api.policy_routes import router as policy_router, install_error_handlers
app.include_router(policy_router)
install_error_handlers(app)   # 422 gọn, không chép lại dữ liệu vào (xem "Lỗi")
```

Chạy riêng để demo: `python -m passaudit.api` → http://127.0.0.1:8000/policy/ (Swagger: `/docs`).

## Quy ước chung

- **Số nguyên lớn luôn là chuỗi thập phân** (`"total": "2807657387458560"`), vì JavaScript chỉ biểu diễn chính xác đến 2⁵³. `*_sci` là bản ký pháp khoa học để hiển thị (`"2.8077×10^15"`).
- **Chỉ nhận chính sách, không nhận mật khẩu người dùng** (R6). `tests/test_api.py::test_api_has_no_field_for_user_passwords` kiểm tra schema OpenAPI không có trường nào tên `password`/`pwd`/`secret`.
- Mật khẩu do `/sample` sinh ra là mới, không lưu, không ghi log. `seed` chỉ để tái lập thử nghiệm.
- Giới hạn (chống tiêu tốn tài nguyên): độ dài ≤ 256, ≤ 16 lớp, |Σ| ≤ 2048, ≤ 20 xâu cấm (mỗi xâu ≤ 64 ký tự), ≤ 50 mật khẩu mỗi lần sinh, ô-tô-mát ≤ 50 000 trạng thái và ≤ 3·10⁷ bước tính.

## Schema chính sách (`PolicyIn`)

```json
{
  "name": "Demo",
  "classes": [
    {"name": "chữ thường", "chars": "abcdefghij", "required": true},
    {"name": "chữ số",     "chars": "0123",       "required": true}
  ],
  "min_length": 3, "max_length": 4,
  "max_run": 2,
  "forbidden": ["ab"],
  "casefold": false
}
```

| Trường | Ý nghĩa |
|---|---|
| `classes[].chars` | các ký tự của lớp C_j; các lớp phải **rời nhau**, không lặp ký tự |
| `classes[].required` | lớp bắt buộc (j ∈ R) |
| `min_length`, `max_length` | ℓ₁ ≤ ℓ₂ (0–256) |
| `max_run` | không quá r ký tự giống hệt nhau liên tiếp; `null` = không giới hạn |
| `forbidden`, `casefold` | xâu con cấm; `casefold` = so khớp không phân biệt hoa/thường |

## Endpoint

| Method & path | Vào | Ra (chính) |
|---|---|---|
| `GET /presets` | — | các chính sách mẫu |
| `POST /validate` | `{policy}` | `ok`, chính sách chuẩn hoá, `alphabet_size`, `warnings[]` |
| `POST /count` | `{policy, explain_length?, guesses_per_second?}` | `total`, `entropy_bits`, `method` (`ie`/`dfa`), `n_states`, `by_length[]`, `explanation`, `bruteforce?` |
| `POST /bruteforce-time` | `{policy, guesses_per_second}` | `total`, thời gian xấu nhất/kỳ vọng |
| `POST /compare` | `{a, b, guesses_per_second}` | `a`, `b` (như `/count` + `time`), `stronger`, `delta_bits`, `log2_ratio`, `ratio_sci`, `rows[]` |
| `POST /reduction` | `{policy}` | mức giảm so với chỉ-độ-dài từng ℓ, cận Bonferroni (T1) |
| `POST /sample` | `{policy, count (1–50), seed?}` | `samples[]`, `space_size`, `expected_rejection_trials` (T3) |
| `POST /verify` | `{policy}` | đối chiếu công thức với vét cạn (chỉ khi ∑\|Σ\|^ℓ ≤ 2 000 000) |

### Ví dụ `/count` (phản hồi thật, rút gọn)

Yêu cầu: chính sách `Demo` ở trên, `explain_length: 3`, `guesses_per_second: 1000`.

```json
{
  "total": "29384", "total_sci": "2.9384×10^4",
  "entropy_bits": 14.842743180731658,
  "method": "dfa", "n_states": 17, "n_edges": 64,
  "by_length": [
    {"length": 3, "count": "1672",  "count_sci": "1.6720×10^3", "entropy_bits": 10.707359132080883},
    {"length": 4, "count": "27712", "count_sci": "2.7712×10^4", "entropy_bits": 14.758223214726724}
  ],
  "explanation": {
    "length": 3, "alphabet_size": 14, "grouped": false, "applies_exactly": false,
    "unconstrained": "2744", "result": "1680",
    "terms": [
      {"subset": [],                        "sign":  1, "removed":  0, "base": 14, "value": "2744"},
      {"subset": ["chữ thường"],            "sign": -1, "removed": 10, "base":  4, "value": "-64"},
      {"subset": ["chữ số"],                "sign": -1, "removed":  4, "base": 10, "value": "-1000"},
      {"subset": ["chữ thường", "chữ số"],  "sign":  1, "removed": 14, "base":  0, "value": "0"}
    ]
  },
  "bruteforce": {"worst_human": "29.4 giây", "expected_human": "14.7 giây", "guesses_per_second": 1000.0, "…": "…"}
}
```

`explanation` luôn là bù trừ **chỉ cho phần lớp ký tự**: 2744 − 64 − 1000 + 0 = 1680. Chính sách này còn có `max_run`/xâu cấm nên số đếm cuối cùng (1672) đến từ ô-tô-mát, và `applies_exactly = false` báo điều đó để giao diện giải thích đúng.
`grouped = true` khi có quá 6 lớp bắt buộc: các số hạng được gộp theo tổng kích thước (`subset = null`, `sign` là hệ số gộp).

### Lỗi

| Tình huống | HTTP | Nội dung |
|---|---|---|
| chính sách sai logic (min > max, ký tự trùng, lớp không rời nhau…) | 422 | `{"detail": {"code": "policy_error", "message": "…tiếng Việt…"}}` |
| chính sách quá phức tạp (bùng nổ trạng thái / quá ngân sách) | 422 | `code: "too_complex"` |
| không có mật khẩu hợp lệ nào (khi `/sample`) | 422 | `code: "empty_policy"` |
| sai kiểu/ngoài giới hạn (độ dài > 256, tốc độ ≤ 0, `NaN`…) | 422 | `{"detail": [{"loc": ["body","policy","max_length"], "msg": "…", "type": "…"}]}` |

Thông báo lỗi kiểm tra dữ liệu **không** chép lại giá trị gửi lên: handler mặc định của FastAPI làm vậy và với `NaN` trong JSON sẽ gây lỗi 500 (đã có test hồi quy `test_rate_must_be_finite_positive`).
