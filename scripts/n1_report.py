#!/usr/bin/env python3
"""Bằng chứng tiêu chí N1 (tái lập được, seed cố định): vét cạn, χ², thời gian ℓ ≤ 128.

Chạy:  python scripts/n1_report.py          → reports/n1_evidence.md
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from passaudit.policy import CharClass, Policy, count_policy, standard_classes  # noqa: E402
from passaudit.policy import bruteforce  # noqa: E402
from passaudit.policy.counting import count_ie_length  # noqa: E402
from passaudit.policy.stats import chi_square_uniformity  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "reports" / "n1_evidence.md"
SEEDS = (1, 2, 3)
CHI_POLICIES: list[tuple[str, Policy]] = [
    ("lớp bắt buộc (Σ=5 ký tự, 3 lớp, ℓ=2..5)", Policy((CharClass("lo", "ab"), CharClass("dg", "12"), CharClass("sy", "#")), 2, 5)),
    ("giới hạn lặp r=1 (Σ=5, ℓ≤5)", Policy((CharClass("lo", "abc"), CharClass("dg", "12")), 0, 5, max_run=1)),
    ("lặp r=2 + cấm 'ab','B1' + casefold (Σ=6, ℓ=2..5)", Policy((CharClass("lo", "abc"), CharClass("up", "AB"), CharClass("dg", "1")), 2, 5, max_run=2, forbidden=("ab", "B1"), casefold=True)),
    ("lớp không bắt buộc, có xâu rỗng (Σ=2, ℓ≤3)", Policy((CharClass("a", "xy", False),), 0, 3)),
]


def main() -> None:
    lines = ["# Bằng chứng tiêu chí N1", "", "Sinh bởi `scripts/n1_report.py` (seed cố định)."]

    # 1) khớp vét cạn trên mọi chính sách (độ dài + lớp bắt buộc) với |Σ| ≤ 6, ℓ ≤ 7
    t0 = time.perf_counter()
    partitions = checks = 0
    for n in range(1, 7):
        for assign, m in bruteforce.set_partitions(n):
            partitions += 1
            sizes = [assign.count(c) for c in range(m)]
            hists = bruteforce.class_presence_histograms(assign, m, 7)
            for l in range(8):
                for rmask in range(1 << m):
                    r = [j for j in range(m) if rmask >> j & 1]
                    brute = bruteforce.count_required_from_histogram(hists[l], rmask)
                    assert count_ie_length(n, [sizes[j] for j in r], l) == brute, (n, assign, r, l)
                    checks += 1
    lines += [
        "",
        "## 1. Khớp vét cạn: mọi chính sách với |Σ| ≤ 6, ℓ ≤ 7",
        "",
        f"- {partitions} phân hoạch của Σ thành lớp (Σ B(n), n=1..6), mọi tập lớp bắt buộc R, mọi ℓ ∈ [0,7]: **{checks} so sánh, 0 sai khác** ({time.perf_counter() - t0:.1f} s).",
        "- Vét cạn liệt kê toàn bộ |Σ|^ℓ xâu (tối đa 6⁷ = 279 936 xâu mỗi phân hoạch).",
        "- Phạm vi: chính sách chỉ gồm độ dài + lớp bắt buộc. Với max_run / xâu cấm, ô-tô-mát được đối chứng trên chính sách ngẫu nhiên cố định seed và bằng Hypothesis (xem tests/), không phải vét cạn mọi chính sách.",
    ]

    # 2) χ²
    lines += ["", "## 2. Kiểm định χ² tính đều của bộ sinh (chính sách ≤ 10⁴ mật khẩu)", "",
              "Mỗi ô kỳ vọng ≥ 20 mẫu (n = 20·|L(P)|). H₀: mọi mật khẩu hợp lệ cùng xác suất. Mức ý nghĩa 0,001.", "",
              "| Chính sách | \\|L(P)\\| | n mẫu | seed | χ² | bậc tự do | p-value | kết luận |", "|---|---:|---:|---:|---:|---:|---:|---|"]
    for name, pol in CHI_POLICIES:
        for sd in SEEDS:
            r = chi_square_uniformity(pol, seed=sd)
            lines.append(f"| {name} | {r.n_valid} | {r.n_samples} | {sd} | {r.statistic:.1f} | {r.df} | {r.p_value:.3f} | {'không bác bỏ H₀' if r.p_value > 0.001 else 'BÁC BỎ H₀'} |")
    lines += ["", "Lưu ý: p-value lớn **không chứng minh** tính đều; tính đều là Định lý 6 (docs/proofs.md §3). χ² chỉ là kiểm tra thực nghiệm bổ sung.",
              "Đối chứng âm (tests/test_sampler.py): bộ sinh chọn độ dài *đều* thay vì ∝ N(ℓ) bị χ² bác bỏ với p < 10⁻⁶."]

    # 3) thời gian
    lines += ["", "## 3. Thời gian đếm với ℓ đến 128", "", "| Chính sách | phương pháp | thời gian (trung vị 9 lần) |", "|---|---|---:|"]
    cases = [
        ("94 ký tự, 4 lớp bắt buộc, ℓ=1..128", Policy(standard_classes(True), 1, 128)),
        ("như trên + max_run=2", Policy(standard_classes(True), 1, 128, max_run=2)),
        ("như trên + cấm 'admin','password' (casefold)", Policy(standard_classes(True), 1, 128, max_run=2, forbidden=("admin", "password"), casefold=True)),
    ]
    for name, pol in cases:
        ts = []
        for _ in range(9):
            t = time.perf_counter()
            res = count_policy(pol)
            ts.append(time.perf_counter() - t)
        ts.sort()
        lines.append(f"| {name} | {res.method} | {ts[4] * 1e3:.2f} ms |")
    OUT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
