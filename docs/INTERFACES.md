# Hợp đồng giao tiếp giữa các mô-đun (R2) — đọc trước khi viết code

Mọi mô-đun mới phải tuân thủ tài liệu này. Nếu cần đổi, ghi rõ lý do ở cuối tệp (mục "Thay đổi") chứ không đổi lặng lẽ.

## 0. Quy tắc chung
* Gốc dự án: `/home/claude/passaudit` (gói Python `passaudit`, cài editable trong `/home/claude/venv`; chạy `/home/claude/venv/bin/python`, `/home/claude/venv/bin/pytest`, `/home/claude/venv/bin/mypy`).
* Python ≥ 3.12, `mypy --strict` phải sạch cho mã trong `passaudit/`; docstring/giải thích bằng **tiếng Việt**, tên hàm/biến bằng tiếng Anh.
* **R1**: lõi thuật toán tự cài đặt (Aho–Corasick, Hopcroft, Bloom, hàm băm, Markov, Monte Carlo, DP mẫu mở khóa, lấy mẫu). Thư viện ngoài (`zxcvbn`, `scipy`) chỉ để *đối chứng* trong test/benchmark. `numpy` được phép như công cụ số học nhanh nhưng không thay thế thuật toán lõi.
* **Mật khẩu của người dùng không bao giờ được gửi lên máy chủ**: không có endpoint nhận mật khẩu cần chấm; việc chấm (audit, Bloom, Markov) chạy trong trình duyệt (TypeScript). Python giữ bản **tham chiếu** + công cụ dựng dữ liệu.
* Dữ liệu thô (không đóng gói, không commit) ở `/home/claude/data_raw/`: `rockyou.txt` (14 344 391 dòng, sắp theo tần suất giảm dần, 14 344 173 xâu duy nhất, UTF-8 hợp lệ trừ 218 dòng), `xato10m.txt` (5 189 454 dòng; đây là tệp mật khẩu của Xato, ~5,19 triệu xâu duy nhất, KHÔNG phải 10 triệu), `Viet74K.txt`, `Viet11K.txt` (GPL-2.0), `google10k.txt` (LDC/Norvig/Kaufman: dùng cho nghiên cứu, giáo dục). Hợp của rockyou và xato: 18 695 249 xâu duy nhất. Nguồn/giấy phép/ngày truy cập (23/12/2026) ghi trong `data/MANIFEST.md` (R5).
* Chỉ đóng gói **dữ liệu dẫn xuất** (bit Bloom, bảng đếm n-gram, danh sách ≤ 10 000 mật khẩu phổ biến nhất), không đóng gói tệp thô.
* Seed cố định ở mọi bộ sinh ngẫu nhiên dùng trong test/benchmark. Số liệu đo hiệu năng chỉ được báo cáo khi đo một mình trên máy; **máy chỉ có 2 lõi và nhiều việc chạy song song**, nên đừng ghi số thời gian đo lúc đó vào tài liệu — hãy viết script đo (`scripts/bench_*.py`) và ghi "sẽ đo lại ở bước nghiệm thu"; chỉ ngưỡng đúng/sai (ví dụ "< 1 s" với biên rộng) được phép kiểm trong test.
* Không giả lập số liệu: nếu không đạt ngưỡng N nào, ghi số thực tế và giới hạn.
* Chỉ sửa tệp trong thư mục được giao. Các tệp dùng chung (`pyproject.toml`, `passaudit/__init__.py`, `passaudit/api/app.py`, `passaudit/policy/*`, `.github/`, `README.md`, `scripts/reproduce.sh`) **do phiên chính sửa**; nếu cần thay đổi, ghi yêu cầu vào báo cáo cuối của bạn.
* Mỗi mô-đun: có `__init__.py` xuất API công khai, test trong `tests/` (tên tệp `test_<mô-đun>_*.py`), property test (Hypothesis, `derandomize`) nơi hợp lý, đối chứng vét cạn nơi hợp lý, và một mục trong chứng minh (`docs/proofs_<mô-đun>.md`, tiếng Việt, theo mẫu M1–M5 của `docs/proofs.md`: phát biểu hình thức, đúng đắn, độ phức tạp, chất lượng/giới hạn, phạm vi kết luận).
* Đánh dấu test chạy > 5 giây bằng `@pytest.mark.slow`.

## 1. Tệp Bloom (`bloom.bin`) — F6/T4/N3
Gói: `passaudit/bloom/`. Tệp nhị phân little-endian:

| offset | kích thước | trường |
|---|---|---|
| 0 | 4 | magic `PABF` |
| 4 | 1 | version = 1 |
| 5 | 1 | k (số hàm băm) |
| 6 | 2 | dự trữ = 0 |
| 8 | 8 | m (số bit), u64 |
| 16 | 8 | n (số phần tử đã nạp), u64 |
| 24 | 4 | hash_id = 1 |
| 28 | 4 | dự trữ = 0 |
| 32 | ⌈m/8⌉ | mảng bit: bit i nằm ở byte `i>>3`, vị trí `i&7` (LSB trước) |

* Khoá = các byte **UTF-8 nguyên văn** của mật khẩu (không đổi hoa/thường, không cắt khoảng trắng).
* Băm (hash_id = 1): `h1 = murmur3_x86_32(key, seed=0)`, `h2 = murmur3_x86_32(key, seed=0x9747b28c)`, chỉ số thứ i (0 ≤ i < k): `(h1 + i·h2) mod m` (số nguyên không dấu, tính chính xác; với m < 2^32, k ≤ 32 thì phép tính < 2^53 nên JavaScript dùng được `Number`, không cần BigInt). `murmur3_x86_32` là bản chuẩn của Austin Appleby; phải tự cài đặt ở cả Python và TypeScript và có vector kiểm thử chung `tests/fixtures/murmur3_vectors.json`.
* Kích thước tệp tối đa **20 000 000 byte** (đã tính 32 byte đầu). Tập nạp: đúng n = 10 000 000 mật khẩu duy nhất = thứ tự hợp nhất [toàn bộ `xato10m.txt` theo thứ tự dòng, rồi `rockyou.txt` theo thứ tự dòng, bỏ trùng] cắt ở 10⁷ xâu đầu (xâu UTF-8 không hợp lệ bị bỏ). Tập còn lại của rockyou (không nạp) dùng làm "âm tính thật" khi đo tỉ lệ dương tính giả (FPR), cùng với 10⁶ xâu ngẫu nhiên cố định seed.
* Giao diện Python: `BloomFilter.create(m, k)`, `.add(b: bytes)`, `.__contains__`, `.save(path)`, `BloomFilter.load(path)`, `optimal_k(m, n)`, `theoretical_fpr(m, k, n)`, `exact_zero_bit_prob(m,k,n)`.

### 1b. Đọc theo đoạn và `audit_dict.bin` (tiện ích)
- Tiện ích đọc `bloom.bin` bằng tiêu đề `Range`: 32 byte đầu, rồi 1 byte cho mỗi trong k vị trí. Nếu trình duyệt bỏ qua `Range` và trả cả tệp thì dùng bộ lọc đầy đủ.
  Chỉ cho phép URL `chrome-extension://` (không bao giờ đọc theo đoạn từ máy chủ).
- `audit_dict.bin`: từ điển và bảng Aho–Corasick dựng sẵn; định dạng mô tả trong `passaudit/audit/compiled.py`, sinh bằng `scripts/build_dictbin.py`.

## 2. Mô hình Markov & ước lượng số lần đoán — F5/T5/N2
Gói: `passaudit/markov/`.
* Bảng chữ cái: các ký tự ASCII in được (0x20–0x7E, 95 ký tự) + ký hiệu kết thúc `$`; mật khẩu có ký tự ngoài ASCII in được bị **bỏ khỏi huấn luyện** và, khi chấm, ký tự lạ được gộp thành một ký hiệu `?` có chi phí cố định (ghi rõ trong tài liệu). Mô hình bậc n (n = 1..4, tham số) với làm trơn có backoff (chọn và chứng minh phương án; ví dụ nội suy Kneser–Ney hoặc add-δ + backoff — phải *chuẩn hoá đúng* để p là phân phối xác suất).
* Ước lượng Monte Carlo (Dell'Amico & Filippone 2015): lấy N mẫu từ mô hình, xếp hạng ước lượng `Ĝ(x) = (1/N) Σ_{i: p(s_i) > p(x)} 1/p(s_i)`. Tài liệu phải chứng minh không chệch và có công thức phương sai; test kiểm bằng mô hình nhỏ có thể liệt kê hết (số đoán chính xác) và bằng khoảng tin cậy.
* **Xuất cho trình duyệt** (`passaudit/web/data/markov_model.json` + `markov_rank_table.json`, tổng ≤ 3 MB sau gzip): bảng **chi phí nguyên** `c = round(−log2 p · 256)` (đơn vị 1/256 bit) để TypeScript chỉ cần tra bảng + cộng số nguyên → kết quả trùng khít Python; bảng xếp hạng gồm các mốc `(cost, estimated_guesses)` đơn điệu để nội suy theo log. Tài liệu `docs/MARKOV_FORMAT.md` mô tả đủ chi tiết để cài đặt lại bằng TypeScript; kèm `tests/fixtures/markov_cases.json` (≥ 200 mật khẩu → cost nguyên, ước lượng số đoán).

## 3. Chấm mật khẩu cục bộ (audit) — F3
Gói: `passaudit/audit/` (bản **tham chiếu Python**; bản TypeScript ở vòng 2 phải trùng fixture).
* Hàm `analyze(password: str) -> AuditResult` (dataclass, `to_dict()` ổn định). Các bộ nhận diện (mỗi bộ trả về danh sách `Match(type, i, j, token, ...)` với `i..j` là chỉ số ký tự, bao gồm hai đầu):
  * `dictionary`: từ trong danh sách mật khẩu phổ biến (≤ 10 000, dẫn xuất), từ tiếng Anh (google10k), âm tiết tiếng Việt (không dấu và có dấu); tìm bằng Aho–Corasick của chính nhóm (`passaudit/automata`); có biến thể hoa/thường.
  * `leet`: thay thế kiểu `a→@/4`, `e→3`, `i→1/!`, `o→0`, `s→$/5`, `t→7`, … (bảng ở `docs/AUDIT_SPEC.md`); khớp từ điển sau khi đảo thay thế; ghi rõ phép thay thế dùng.
  * `keyboard`: các đường đi liền kề trên bàn phím QWERTY (kể cả hàng số, shift) dài ≥ 3, theo số lần đổi hướng.
  * `date`: ngày/tháng/năm dạng `ddmmyyyy`, `ddmmyy`, `yyyymmdd`, `mmddyyyy`, có hoặc không có dấu ngăn, năm 1900–2099, ngày/tháng hợp lệ.
  * `repeat`, `sequence` (abc, 123, 987…), `bruteforce` (phần còn lại theo kích thước lớp ký tự).
* Ước lượng số lần đoán `guesses` bằng cách tối thiểu hoá đường phủ (quy hoạch động như zxcvbn nhưng **tự cài đặt và tự định nghĩa công thức**, mô tả ở `docs/AUDIT_SPEC.md`). Kết quả: `score` 0–4, `guesses_log10`, `patterns`, `feedback` (tiếng Việt: lý do + gợi ý), `crack_time_text` theo vài tốc độ thử.
* Dữ liệu dùng bởi audit đặt ở `passaudit/web/data/` (JSON/txt nhỏ) để trình duyệt tải được: `common_passwords.txt` (≤ 10 000 dòng đầu tiên theo tần suất, đã lọc xâu < 3 ký tự), `english_words.txt`, `vi_syllables.txt`.
* Test chung hai ngôn ngữ: `tests/fixtures/audit_cases.json` (≥ 300 ca: mật khẩu → danh sách `[type,i,j]` đã sắp xếp, `score`, `guesses_log10` làm tròn 3 chữ số).

## 4. Cụm từ tiếng Việt, PIN, mẫu mở khóa — F4/F7/T6
Gói: `passaudit/pins/`, `passaudit/passphrase/`.
* `count_pins(length, ...)`, `pin_stats()`; `count_patterns(length)`, `total_patterns(lo, hi)`; `patterns_by_length()` phải cho 4:1624, 5:7152, 6:26016, 7:72912, 8:140704, 9:140704, tổng 4–9 = **389 112**. Quy tắc: đường đi qua các điểm rời nhau của lưới 3×3, không nhảy qua điểm chưa dùng (đoạn thẳng giữa hai điểm không đi qua điểm giữa chưa dùng). DP trên (tập đã dùng, điểm cuối), kiểm vét cạn (DFS trực tiếp) cho mọi độ dài.
* Cụm từ: danh sách đúng `2^12 = 4096` âm tiết tiếng Việt `passaudit/web/data/vi_wordlist.txt` (chọn có nguyên tắc từ Viet74K/Viet11K, ghi tiêu chí), sinh bằng `secrets`; entropy = `words × 12` bit (ghi chú: dùng biến thể không dấu thì số từ phân biệt giảm — phải tính đúng); API Python `generate_passphrase(words, sep, capitalize, add_digit, rng)`, đối chứng χ² độ đều.

## 5. Máy chủ (FastAPI) — do phiên chính tích hợp
* `/api/policy/*` đã có. Sẽ thêm `/api/pins/*`, `/api/passphrase/*` (chỉ dữ liệu không nhạy cảm), `/api/meta/acceptance` (bảng nghiệm thu). **Không có endpoint nhận mật khẩu cần chấm.**
* Tệp tĩnh: `passaudit/web/` (trang), `passaudit/web/js/` (TypeScript đã biên dịch), `passaudit/web/data/` (dữ liệu cho trình duyệt: `bloom.bin`, mô hình Markov, từ điển).

## 6. Giao diện TypeScript (vòng 2) — chữ ký tham chiếu
```ts
// web/js/ (biên dịch từ ts/src/)
export function murmur3_32(key: Uint8Array, seed: number): number;
export class Bloom { static fromBuffer(b: ArrayBuffer): Bloom; has(pw: string): boolean; readonly m: number; readonly k: number; readonly n: number; }
export function analyze(pw: string, data: AuditData): AuditResult;      // trùng fixture Python
export class MarkovEstimator { static fromJson(model: unknown, ranks: unknown): MarkovEstimator; cost(pw: string): number; guesses(pw: string): number; }
export function generatePassphrase(words: string[], opts): string;      // crypto.getRandomValues
```

## Thay đổi
* Mô hình Markov cho trình duyệt là tệp nhị phân `markov_model.bin` (uint16 LE) thay vì JSON — xem `MARKOV_FORMAT.md`.
* Phần lõi chấm điểm của giao diện tách thành `ts/src/ui/engine.ts` (dùng chung trang web và service worker của tiện ích).
* Máy chủ thêm `/api/pins/*`, `/api/passphrase/entropy`, `/api/meta/acceptance`; `/` nay là trang chủ (trước chuyển hướng sang `/policy/`).
