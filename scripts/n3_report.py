#!/usr/bin/env python
"""Nghiệm thu N3 (Bloom): kích thước, âm tính giả, FPR đo vs lý thuyết, thí nghiệm T4. Tất định (seed cố định).

Chạy: python scripts/n3_report.py  → reports/n3_bloom.md và reports/n3_bloom.json
Số thời gian chỉ mang tính tham khảo; đo lại ở bước nghiệm thu khi máy rảnh.
"""

from __future__ import annotations

import json
import random
import statistics
import string
import sys
import time
from itertools import islice
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from passaudit.bloom import BloomFilter, exact_fpr_ideal, optimal_k, theoretical_fpr, wilson_interval, zero_bit_prob  # noqa: E402
from passaudit.bloom.corpus import RAW_DIR, CorpusStats, iter_unique  # noqa: E402

BLOOM = ROOT / "passaudit" / "web" / "data" / "bloom.bin"
ASCII95 = string.printable[:95]
N_RANDOM = 1_000_000
N_REAL = 1_000_000


def fpr_row(name: str, fp: int, trials: int, m: int, k: int, n: int, fill: float) -> dict[str, object]:
    lo, hi = wilson_interval(fp, trials)
    approx = theoretical_fpr(m, k, n)
    return {
        "set": name, "trials": trials, "false_positives": fp, "fpr_measured": fp / trials,
        "ci95_wilson": [lo, hi], "fpr_theory_approx": approx, "fpr_from_fill_pow_k": fill**k,
        "theory_within_ci": lo <= approx <= hi, "ratio_measured_over_theory": (fp / trials) / approx,
    }


def main_experiment() -> dict[str, object]:
    bf = BloomFilter.load(BLOOM)
    fill = bf.fill_ratio()
    size = BLOOM.stat().st_size
    rng = random.Random(20261223)
    random_negs = {"".join(rng.choice(ASCII95) for _ in range(rng.randint(12, 20))).encode() for _ in range(N_RANDOM)}
    real_negs: list[bytes] = []
    false_neg = 0
    members = 0
    collisions = 0
    t0 = time.perf_counter()
    stats = CorpusStats()
    for i, key in enumerate(iter_unique(bf.n + N_REAL, RAW_DIR, stats), 1):
        if i <= bf.n:
            members += 1
            if key not in bf:
                false_neg += 1
        else:
            real_negs.append(key)
        if key in random_negs:
            random_negs.discard(key)
            collisions += 1
    scan_s = time.perf_counter() - t0
    fp_rand = sum(1 for key in random_negs if key in bf)
    fp_real = sum(1 for key in real_negs if key in bf)
    # độ trễ một truy vấn (tham khảo, đo khi máy có thể đang bận)
    sample = list(islice(iter(random_negs), 20_000))
    lat = []
    for key in sample:
        t = time.perf_counter()
        key in bf
        lat.append((time.perf_counter() - t) * 1e6)
    lat.sort()
    return {
        "file_bytes": size, "limit_bytes": 20_000_000, "m": bf.m, "k": bf.k, "n": bf.n,
        "bits_per_item": bf.m / bf.n, "fill_ratio": fill, "fill_theory": 1 - zero_bit_prob(bf.m, bf.k, bf.n),
        "members_checked": members, "false_negatives": false_neg,
        "random_negatives_after_removing_collisions": len(random_negs), "random_collisions_removed": collisions,
        "rows": [
            fpr_row("10^6 xâu ngẫu nhiên 12–20 ký tự ASCII (seed 20261223)", fp_rand, len(random_negs), bf.m, bf.k, bf.n, fill),
            fpr_row("10^6 mật khẩu rockyou THẬT chưa nạp (ngay sau mốc 10^7)", fp_real, len(real_negs), bf.m, bf.k, bf.n, fill),
        ],
        "scan_seconds_busy_machine": scan_s,
        "query_latency_us_python": {"median": statistics.median(lat), "p99": lat[int(0.99 * len(lat))]},
    }


def t4_experiment() -> list[dict[str, float]]:
    """Bộ lọc nhỏ m = 2048, n = 200: nhiều bộ lọc độc lập cho mỗi k; so với lý thuyết xấp xỉ và chính xác."""
    m, n, reps, q = 2048, 200, 30, 20_000
    rng = random.Random(7)
    out = []
    for k in (1, 2, 4, 7, 10, 14):
        zeros, fps, trials = 0.0, 0, 0
        for _ in range(reps):
            bf = BloomFilter.create(m, k)
            keys = {rng.getrandbits(64).to_bytes(8, "little") for _ in range(n)}
            for key in keys:
                bf.add(key)
            zeros += 1 - bf.fill_ratio()
            for _ in range(q):
                probe = rng.getrandbits(64).to_bytes(8, "little") + b"?"
                fps += probe in bf
                trials += 1
        lo, hi = wilson_interval(fps, trials)
        out.append({
            "k": k, "zero_bit_measured": zeros / reps, "zero_bit_theory": zero_bit_prob(m, k, n),
            "fpr_measured": fps / trials, "ci95_lo": lo, "ci95_hi": hi,
            "fpr_theory_approx": theoretical_fpr(m, k, n), "fpr_exact_ideal": exact_fpr_ideal(m, k, n),
        })
    return out


def render(main: dict[str, object], t4: list[dict[str, float]]) -> str:
    rows = main["rows"]
    assert isinstance(rows, list)
    L = [
        "# N3 — Bộ lọc Bloom (kết quả đo thật)", "",
        "Sinh bởi `scripts/n3_report.py` (seed cố định). Thời gian chỉ tham khảo (đo khi máy có thể bận).", "",
        "## Kích thước và âm tính giả", "",
        "| Chỉ tiêu | Kết quả | Ngưỡng |", "|---|---|---|",
        f"| Số mật khẩu đã lộ nạp (duy nhất) | {main['n']:,} | ≥ 10 000 000 |",
        f"| Kích thước tệp | {main['file_bytes']:,} byte | ≤ 20 000 000 byte |",
        f"| m (bit), k | {main['m']:,}; {main['k']} ({main['bits_per_item']:.3f} bit/phần tử) | — |",
        f"| Tỉ lệ bit bằng 1 (đo / lý thuyết 1−e^(−kn/m)) | {main['fill_ratio']:.5f} / {1 - (1 - 1 / main['m']) ** (main['k'] * main['n']):.5f} | — |",
        f"| Âm tính giả trên cả {main['members_checked']:,} phần tử đã nạp | **{main['false_negatives']}** | 0 (chứng minh T4) |", "",
        "## Tỉ lệ dương tính giả (FPR)", "",
        "| Tập âm tính | Số truy vấn | Dương tính giả | FPR đo | CI 95 % (Wilson) | Lý thuyết xấp xỉ | Trong CI? |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lo, hi = r["ci95_wilson"]
        L.append(f"| {r['set']} | {r['trials']:,} | {r['false_positives']:,} | {r['fpr_measured']:.6f} | "
                 f"[{lo:.6f}; {hi:.6f}] | {r['fpr_theory_approx']:.6f} | {'có' if r['theory_within_ci'] else '**không**'} |")
    lat = main["query_latency_us_python"]
    L += ["", f"Truy vấn đơn (Python thuần, tham khảo): trung vị {lat['median']:.1f} µs, p99 {lat['p99']:.1f} µs. "
          "Độ trễ trong trình duyệt (mục tiêu < 50 ms/lần gõ) được đo riêng ở bước nghiệm thu giao diện.", "",
          "## Thí nghiệm T4 trên bộ lọc nhỏ (m = 2048, n = 200; 30 bộ lọc độc lập × 20 000 truy vấn mỗi k)", "",
          "| k | bit 0: đo | bit 0: (1−1/m)^kn | FPR đo | CI 95 % | xấp xỉ (1−e^(−kn/m))^k | chính xác (băm lý tưởng) |",
          "|---|---|---|---|---|---|---|"]
    for r in t4:
        L.append(f"| {r['k']:.0f} | {r['zero_bit_measured']:.5f} | {r['zero_bit_theory']:.5f} | {r['fpr_measured']:.5f} | "
                 f"[{r['ci95_lo']:.5f}; {r['ci95_hi']:.5f}] | {r['fpr_theory_approx']:.5f} | {r['fpr_exact_ideal']:.5f} |")
    L += ["", f"k tối ưu theo công thức: k = round((m/n)·ln 2) = {optimal_k(2048, 200)} (m/n = {2048 / 200:.2f}).", ""]
    return "\n".join(L)


def main() -> None:
    main_res = main_experiment()
    t4 = t4_experiment()
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "n3_bloom.json").write_text(json.dumps({"main": main_res, "t4": t4}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md = render(main_res, t4)
    (ROOT / "reports" / "n3_bloom.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
