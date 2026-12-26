#!/usr/bin/env python
"""Sinh passaudit/web/data/acceptance.json: mỗi yêu cầu đề tài 15 → kết quả đo được, trạng thái, bằng chứng.

Số đo lấy từ reports/*.json khi có; phần mô tả viết tay. Chạy sau các script đo.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "reports"


def load(name: str) -> Any:
    return json.loads((R / name).read_text(encoding="utf-8"))


def vn(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def main() -> None:
    bloom = load("n3_bloom.json")["main"]
    n2 = load("n2_evidence.json")["sets"]
    br = load("n3_browser.json")
    web, ext = br["web"], br["extension"]
    sp = [v["spearman"] for v in n2.values()]
    items: list[dict[str, Any]] = []

    def add(i: str, title: str, req: str, result: str, ev: list[str], status: str = "done") -> None:
        items.append({"id": i, "group": i[0], "title": title, "requirement": req, "status": status, "result": result, "evidence": ev})

    add("F1", "Soạn chính sách, đếm chính xác", "Trình soạn chính sách; số mật khẩu hợp lệ (số nguyên lớn) và entropy.",
        "Trang /policy/ + API; bù trừ và ô-tô-mát tích, số nguyên lớn.", ["passaudit/policy/", "docs/API_policy.md"])
    add("F2", "So sánh chính sách, thời gian dò", "So sánh hai chính sách; ước lượng thời gian vét cạn theo tốc độ nhập.",
        "So sánh A/B, biểu đồ theo độ dài, thời gian theo tốc độ người dùng nhập.", ["passaudit/policy/compare.py", "tests/test_compare.py"])
    add("F3", "Tiện ích chấm mật khẩu cục bộ", "Phát hiện từ điển, bàn phím, ngày tháng, a→@; chạy hoàn toàn cục bộ.",
        "Tiện ích Manifest V3 (popup + huy hiệu trên ô mật khẩu) và trang /audit/; bản TS trùng bản Python trên 401 ca. Đã nạp thử trong Chromium (Playwright); chưa thử tay trên Chrome/Edge của người dùng.",
        ["extension/", "docs/AUDIT_SPEC.md", "reports/n3_browser.md"])
    add("F4", "Sinh đều và cụm từ tiếng Việt", "Sinh mật khẩu đều trong tập thoả chính sách; cụm từ từ danh sách tiếng Việt.",
        "Sampler theo số đếm (máy chủ) và lấy mẫu loại bỏ (trình duyệt); 4096 âm tiết, 12 bit/từ (bỏ dấu: ≈ 9,84 bit/từ).", ["docs/proofs.md §3", "docs/proofs_passphrase.md"])
    add("F5", "Markov và so sánh với entropy", "Mô hình Markov bậc n trên dữ liệu công khai; so sánh số đoán với entropy chính sách.",
        "Bậc 1–3 ở Python (trình duyệt dùng bậc 2); trang /audit/ đặt cạnh nhau: mẫu, Markov, entropy lý thuyết.", ["passaudit/markov/", "reports/n2_evidence.md"])
    add("F6", "Kiểm tra mật khẩu đã lộ bằng Bloom", "Bộ lọc Bloom nhúng trong tiện ích, hoàn toàn cục bộ.",
        f"Bloom nhúng trong tiện ích: n = {bloom['n']:,}".replace(",", " ") + f"; {bloom['file_bytes']:,} byte.".replace(",", " "), ["extension/data/bloom.bin", "reports/n3_bloom.md"])
    add("F7", "PIN và mẫu mở khóa", "Đếm PIN và mẫu 3×3 (không nhảy qua điểm chưa dùng), theo độ dài.",
        "Tổng mẫu 4–9 = 389 112; bảng PIN 4–8 chữ số; lưới tương tác.", ["passaudit/pins/", "/pins/"])

    add("T1", "Bù trừ cho N(ℓ)", "Chứng minh, kiểm vét cạn, định lượng mức giảm do bắt buộc lớp.",
        "Chứng minh + 24 064 so sánh vét cạn không sai khác; bảng mức giảm; thêm chứng minh Lean 4.", ["docs/proofs.md §1", "lean/", "reports/reduction_table.md"])
    add("T2", "Ô-tô-mát tích, Aho–Corasick, Hopcroft", "Biên dịch chính sách; tối thiểu hoá Hopcroft; chứng minh công thức đếm và lũy thừa ma trận.",
        "AC đầy đủ, Hopcroft (đối chứng Moore, số đếm không đổi). Với chính sách thường gặp ô-tô-mát đã tối thiểu sẵn; chỉ giảm khi có tiền tố cấm tương đương.",
        ["docs/proofs_automata.md", "docs/proofs.md §2", "reports/automata_states.md"])
    add("T3", "Sinh đều và loại bỏ", "Chứng minh xác suất bằng nhau; so số lần lặp kỳ vọng.",
        "Chứng minh cả hai; ℓ = 8 (4 lớp): kỳ vọng 2,17 lần thử.", ["docs/proofs.md §3", "docs/proofs_passphrase.md"])
    add("T4", "Lý thuyết Bloom", "Không âm tính giả; (1−1/m)^{kn}; k ≈ (m/n)ln2; giải thích xấp xỉ.",
        "Chứng minh đủ, kèm thí nghiệm m = 2048 và ghi chú sai lệch của băm đôi (5–9 % ở m nhỏ).", ["docs/proofs_bloom.md", "reports/n3_bloom.md"])
    add("T5", "Monte Carlo Dell'Amico–Filippone", "Chứng minh không chệch, đánh giá phương sai theo số mẫu.",
        "Chứng minh + kiểm trên mô hình liệt kê được.", ["docs/proofs_markov.md", "tests/test_markov_core.py"])
    add("T6", "DP mẫu mở khóa", "DP trên (tập đã dùng, điểm cuối); tổng 4–9 = 389 112.",
        "DP = vét cạn DFS = 389 112.", ["docs/proofs_pins.md", "tests/test_pins_patterns.py"])

    add("N1", "Số đếm, tốc độ, tính đều", "Khớp vét cạn |Σ| ≤ 6, ℓ ≤ 7; ℓ ≤ 128 dưới 1 giây; χ² với ≤ 10⁴ mật khẩu.",
        "0 sai khác; 0,2–132 ms cho ℓ = 1..128; χ² 4 chính sách × 3 seed đều p > 0,05.", ["reports/n1_evidence.md"])
    add("N2", "So với zxcvbn trên ≥ 10⁵ mật khẩu", "Spearman, phân tích ca lệch lớn; Monte Carlo có khoảng tin cậy.",
        f"Spearman {vn(min(sp))}–{vn(max(sp))} (bậc 2 và 3; 100 000 mật khẩu giữ ra từ rockyou và 20 000 từ xato). Tương quan ở mức vừa; ca lệch lớn được liệt kê (mật khẩu hiếm đã che).",
        ["reports/n2_evidence.md"])
    add("N3", "Bloom ≥ 10⁷, ≤ 20 MB, FPR khớp lý thuyết", "≥ 10⁷ mật khẩu lộ, ≤ 20 MB, FPR đo khớp lý thuyết.",
        f"n = 10⁷, {bloom['file_bytes']:,} byte (20 MB thập phân); FPR đo ≈ 0,0456 % và 0,0445 %, lý thuyết 0,0459 % (trong CI 95 %).".replace(",000,000", " 000 000"), ["reports/n3_bloom.md"])
    cold = max(ext["cold_start_ms"])
    first = max(ext["first_key_after_focus_ms"])
    worst = max(web["frame_ms"]["max_ms"], ext["popup_roundtrip_ms"]["max_ms"], cold, first)
    leaks = len(web["requests_containing_password"]) + len(ext["requests_containing_password"])
    add("N3b", "Phản hồi < 50 ms, không gửi dữ liệu", "< 50 ms mỗi lần gõ; kiểm chứng bằng theo dõi mạng của trình duyệt.",
        f"Trang web: xử lý p99 {vn(web['handler_ms']['p99_ms'])} ms, đến khung hình vẽ lớn nhất {vn(web['frame_ms']['max_ms'], 1)} ms. Tiện ích: popup lớn nhất {vn(ext['popup_roundtrip_ms']['max_ms'], 1)} ms; "
        f"khởi động nguội (3 lần) lớn nhất {vn(cold, 1)} ms; lần gõ đầu sau khi chọn ô mật khẩu {vn(first, 1)} ms. Yêu cầu mạng khi gõ: {web['requests_while_typing']}; yêu cầu chứa mật khẩu: {leaks}. "
        "Đo trên Windows 11 bằng Chromium của Playwright; độ trễ huy hiệu trên trang chưa đo riêng.",
        ["reports/n3_browser.md", "scripts/n3_browser.py"], "done" if worst < 50 and not web["requests_while_typing"] and not leaks else "partial")

    add("R2", "Hợp đồng REST, không nhận mật khẩu", "API kiểm tra dữ liệu vào; không có điểm cuối nhận mật khẩu cần chấm.",
        "Có test cho dữ liệu sai và danh sách route.", ["tests/test_api.py"])
    add("R3", "Độ phủ và kiểm thử đột biến", "Độ phủ nhánh ≥ 85 %; kiểm thử đột biến lõi.",
        "Độ phủ nhánh+dòng 97 % toàn gói. Đột biến bị phát hiện: counting 257/262, Bloom 291/317, PIN/mẫu 355/376, Aho–Corasick 198/223, Hopcroft 255/316, Markov model 428/497, Monte Carlo 77/102, stats 96/124, audit 1071/1550 (69 %, còn yếu nhất).",
        ["reports/mutation_counting.md", "reports/mutation_bloom.md", "reports/mutation_pins.md", "reports/mutation_rest.md"])
    add("R5", "Danh mục dữ liệu", "Nguồn, giấy phép, ngày truy cập, mã băm.", "Đủ; lưu ý GPL-2.0 (danh sách tiếng Việt) và điều kiện LDC (google10k).", ["data/MANIFEST.md"])
    add("R8", "Benchmark trung vị/IQR", "Đo hiệu năng có cấu hình máy.", "Trung vị + IQR, 15 lần lặp.", ["reports/bench_counting.md", "reports/bench_modules.md"])
    add("R9", "CI gồm Lean", "CI chạy kiểu tĩnh, test, Lean không sorry.",
        "GitHub Actions chạy thành công cả ba công việc Python, TypeScript và Lean (lần chạy số 5, commit 2e3ec6d).", [".github/workflows/ci.yml"])
    add("R7", "Bản phát hành", "Gói chạy được kèm hướng dẫn.", "Mã nguồn đã đẩy lên GitHub, có README và bản triển khai web; chưa gắn thẻ phiên bản v1.0.", ["README.md"], "partial")

    notes = [
        "Điểm và số đoán là ước lượng theo mô hình, không phải cam kết an toàn; entropy lý thuyết chỉ đúng khi chọn ngẫu nhiên đều.",
        "Tiện ích gửi mật khẩu từ content script đến service worker CỦA CHÍNH NÓ bằng tin nhắn nội bộ trình duyệt (không qua mạng).",
        "Tiện ích chạy trên mọi trang http/https nên trình duyệt sẽ cảnh báo quyền đọc trang; nó không lưu và không gửi gì ra ngoài.",
        "Bộ chấm chỉ chấm 256 ký tự đầu. Mô hình Markov chỉ biết ASCII in được: ký tự có dấu tính chi phí cố định.",
        "Số đo thời gian lấy trên máy dựng 2 lõi (riêng N3b đo trên Windows 11); máy khác sẽ khác.",
    ]
    doc = {"generated": date.today().isoformat(), "items": items, "notes": notes}
    (ROOT / "passaudit" / "web" / "data" / "acceptance.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(items), "mục")


if __name__ == "__main__":
    main()
