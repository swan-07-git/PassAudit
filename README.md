# PassAudit — đánh giá chính sách mật khẩu bằng phép đếm (Đề tài 15, Toán rời rạc)

Ứng dụng web + tiện ích trình duyệt: đếm chính xác số mật khẩu của một chính sách, chấm một mật khẩu **ngay trên máy**, tra 10 triệu mật khẩu đã lộ, sinh mật khẩu, đếm PIN và mẫu mở khóa. Mật khẩu không bao giờ được gửi lên máy chủ.

## Chạy web (một lệnh)

```bash
python -m venv .venv
. .venv/bin/activate                 # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e . --no-deps
python -m passaudit.api              # mở http://127.0.0.1:8000/
```
Không cần Node: JavaScript đã được biên dịch sẵn trong `passaudit/web/js/`.

## Cài tiện ích trình duyệt (Chrome / Edge ≥ 110)
1. Mở `chrome://extensions` (Edge: `edge://extensions`), bật **Developer mode**.
2. Chạy một lần `python scripts/build_extension.py` (chép bộ lọc Bloom và mô hình vào `extension/data/`; không cần cài thêm gì).
3. **Load unpacked** → chọn thư mục `extension/`.
4. Bấm biểu tượng PassAudit, hoặc gõ vào một ô mật khẩu trên trang web bất kỳ để thấy huy hiệu điểm.

Tiện ích không xin quyền nào ngoài content script; CSP `connect-src 'self'`. Nó chạy trên mọi trang http/https nên trình duyệt sẽ nhắc về quyền đọc trang.

## Trang
| Đường dẫn | Nội dung |
|---|---|
| `/` | Trang chủ |
| `/policy/` | F1, F2 (bù trừ, ô-tô-mát, so sánh, thời gian dò) |
| `/audit/` | F3, F5, F6 |
| `/generate/` | F4 (cụm từ tiếng Việt, mật khẩu đều theo chính sách) |
| `/pins/` | F7 |
| `/acceptance/` | Bảng nghiệm thu từng yêu cầu F/T/N/R |

## Kiểm thử và tái lập
```bash
pip install -r requirements-dev.txt
bash scripts/reproduce.sh                         # mypy, pytest + độ phủ, các bằng chứng, TS
cd ts && npm ci && npm run typecheck && npm test  # TS trùng Python trên fixture
pip install -r requirements-extra.txt             # chỉ cho đo trình duyệt và kiểm thử đột biến
python scripts/n3_browser.py                      # cần máy chủ ở cổng 8765 và `playwright install chromium`
```
Dựng lại dữ liệu từ nguồn thô (không kèm theo, xem `data/MANIFEST.md`): `scripts/build_bloom.py`, `train_markov.py`, `build_audit_data.py`, `build_wordlist.py`, rồi `npm run build`, `build_extension.py`.

## Cấu trúc
```
passaudit/policy/     đếm (bù trừ, ô-tô-mát), sampler, so sánh          (Hằng)
passaudit/audit/      bộ chấm F3 (bản tham chiếu Python)                (Phương)
passaudit/automata/   Aho–Corasick, Hopcroft                            (Phương)
passaudit/markov/     Markov Witten–Bell, Monte Carlo                   (Phương)
passaudit/bloom/      bộ lọc Bloom, lý thuyết                           (Nga)
passaudit/pins/ passphrase/   PIN, mẫu mở khóa, cụm từ                  (Nga)
passaudit/api/ web/   REST, giao diện        ts/  mã TypeScript        extension/  tiện ích MV3
docs/ reports/ lean/ data/ tests/ scripts/
```
Tên trong ngoặc là phần việc theo bảng phân công; **mỗi người cần đọc, chạy thử và hiểu phần mang tên mình trước khi bảo vệ.**

## Tài liệu
`docs/proofs.md` (T1–T3) · `proofs_automata.md` · `proofs_bloom.md` (T4) · `proofs_markov.md` (T5) · `proofs_pins.md` (T6) · `proofs_passphrase.md` · `AUDIT_SPEC.md` · `proofs_audit.md` · `MARKOV_FORMAT.md` · `API_policy.md`.

## Giới hạn đã biết
- Điểm và số đoán là ước lượng theo mô hình; tương quan Spearman với zxcvbn chỉ 0,65–0,72.
- Mật khẩu ghép từ 3 mẫu dễ đoán (vd. `Nguyen@1995`) vẫn có thể được “Khá”, vì mỗi mẫu thêm bị phạt 10⁴ (như zxcvbn); xem thời gian dò ngoại tuyến bên cạnh điểm.
- Markov trong trình duyệt là bậc 2 (bậc 3 chỉ ở báo cáo nghiên cứu); ký tự ngoài ASCII in được tính chi phí cố định.
- Băm đôi trong Bloom không phải băm lý tưởng (ở bộ lọc nhỏ FPR cao hơn 5–9 %; ở cỡ thật nằm trong CI).
- Kiểm thử đột biến mới chạy cho đếm, Bloom, PIN/mẫu; chưa cho audit, Markov, automata.
- `ci.yml` chưa chạy trên GitHub. Lean hình thức hoá định lý bù trừ, không hình thức hoá ô-tô-mát.
- Tiện ích: lần gõ đầu sau khi service worker bị trình duyệt tắt (nhàn rỗi) mất khoảng 140 ms trên máy đo, vượt ngưỡng 50 ms; các lần sau khoảng 31 ms.
- Tiện ích mới được thử tự động trong Chromium, chưa thử tay trên Chrome/Edge thật.
- Danh sách tiếng Việt dẫn xuất từ dữ liệu GPL-2.0.
