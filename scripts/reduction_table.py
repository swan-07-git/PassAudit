#!/usr/bin/env python3
"""Bảng định lượng T1 (mức giảm do bắt buộc đủ lớp) và T3 (số lần thử kỳ vọng của lấy mẫu loại bỏ).

Chạy:  python scripts/reduction_table.py   → reports/reduction_table.md
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from passaudit.policy import CharClass, Policy, count_policy, expected_rejection_trials, reduction_report, standard_classes  # noqa: E402
from passaudit.policy.compare import sci  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "reports" / "reduction_table.md"


def main() -> None:
    lines = ["# Bảng định lượng (kết quả tính toán — loại (b) theo M5)", "", "Sinh bởi `scripts/reduction_table.py`.", "",
             "## T1 — Mức giảm khi bắt buộc đủ 4 lớp (|Σ|=94: 26+26+10+32) so với chỉ quy định độ dài", "",
             "| ℓ | 94^ℓ | N(ℓ) | mất đi | bit mất | cận dưới | cận trên |", "|---:|---:|---:|---:|---:|---:|---:|"]
    rows = {r.length: r for r in reduction_report(Policy(standard_classes(True), 1, 64))}
    for l in (4, 6, 8, 10, 12, 16, 20, 32, 64):
        r = rows[l]
        lines.append(f"| {l} | {sci(r.baseline)} | {sci(r.count)} | {float(r.lost_fraction) * 100:.2f}% | {r.bits_lost:.3f} | {float(r.lower_bound) * 100:.2f}% | {float(r.upper_bound) * 100:.2f}% |")
    lines += ["", "Cột «cận dưới/trên» là max_j(1−p_j)^ℓ và min(1, Σ_j(1−p_j)^ℓ) (Định lý 3).", "",
              "## T3 — Số lần thử kỳ vọng của lấy mẫu loại bỏ (|⊔Σ^ℓ| / |L(P)|)", "",
              "Bộ sinh đều theo số đếm luôn cần đúng 1 lần dựng mẫu, bất kể chính sách chặt đến đâu.", "",
              "| Chính sách | \\|L(P)\\| | E[số lần thử] |", "|---|---:|---:|"]
    singles = tuple(CharClass(f"c{i}", chr(97 + i)) for i in range(8))
    pols = [
        ("94 ký tự, ℓ=8, đủ 4 lớp", Policy(standard_classes(True), 8, 8)),
        ("94 ký tự, ℓ=12, đủ 4 lớp", Policy(standard_classes(True), 12, 12)),
        ("94 ký tự, ℓ=8, đủ 4 lớp, r=1 (không hai ký tự giống liền nhau)", Policy(standard_classes(True), 8, 8, max_run=1)),
        ("94 ký tự, ℓ=8, đủ 4 lớp, cấm 'admin','password' (casefold)", Policy(standard_classes(True), 8, 8, forbidden=("admin", "password"), casefold=True)),
        ("62 ký tự (thường+hoa+số), ℓ=6, đủ 3 lớp", Policy(standard_classes(True)[:3], 6, 6)),
        ("8 lớp đơn ký tự, ℓ=8 (hoán vị: 8!)", Policy(singles, 8, 8)),
    ]
    for name, p in pols:
        tot = count_policy(p).total
        e = expected_rejection_trials(p, tot)
        assert e is not None
        lines.append(f"| {name} | {sci(tot)} | {float(e):.2f} |")
    OUT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
