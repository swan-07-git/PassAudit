#!/usr/bin/env python
"""R8: benchmark các mô-đun audit, Aho–Corasick, Hopcroft, Bloom, Markov, mẫu mở khóa (trung vị và IQR).

Ghi reports/bench_modules.{md,json}. Chạy khi máy rảnh; dữ liệu vào cố định seed.
"""

from __future__ import annotations

import json
import os
import platform
import random
import statistics
import sys
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from passaudit.audit import analyze, default_data  # noqa: E402
from passaudit.automata import AhoCorasick, minimize  # noqa: E402
from passaudit.bloom import BloomFilter  # noqa: E402
from passaudit.markov import MarkovModel  # noqa: E402
from passaudit.pins.patterns import patterns_by_length  # noqa: E402
from passaudit.policy import CharClass, Policy, compile_explicit  # noqa: E402

REPEATS = 15


def measure(fn: Callable[[], object], per: int = 1) -> dict[str, float]:
    fn()
    fn()
    xs = []
    for _ in range(REPEATS):
        t = time.perf_counter()
        fn()
        xs.append((time.perf_counter() - t) * 1000 / per)
    q = statistics.quantiles(xs, n=4)
    return {"median_ms": statistics.median(xs), "iqr_ms": q[2] - q[0], "min_ms": min(xs), "max_ms": max(xs)}


def main() -> None:
    rng = random.Random(2026)
    alpha = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$"
    pws = ["".join(rng.choice(alpha) for _ in range(rng.randint(8, 20))) for _ in range(500)]
    data = default_data()
    long_pw = "".join(rng.choice(alpha) for _ in range(200))
    patterns = [w for w in (ROOT / "passaudit/web/data/common_passwords.txt").read_text(encoding="utf-8").split("\n") if w]
    ac = AhoCorasick(patterns, casefold=True)
    text = "".join(rng.choice(alpha) for _ in range(20000))
    pol = Policy((CharClass("a", "abcdefghij"), CharClass("b", "0123456789")), 4, 8, max_run=2, forbidden=("abc", "cab", "123"))
    dfa = compile_explicit(pol, max_states=5000)
    bloom = BloomFilter.load(ROOT / "passaudit/web/data/bloom.bin")
    keys = [p.encode() for p in pws]
    mm = MarkovModel(2).fit(patterns)
    mat = mm.cost_matrix()
    cases = [
        ("audit: một mật khẩu 8–20 ký tự", lambda: [analyze(p, data) for p in pws], len(pws)),
        ("audit: một mật khẩu 200 ký tự", lambda: analyze(long_pw, data), 1),
        (f"Aho–Corasick: dựng {len(patterns)} mẫu", lambda: AhoCorasick(patterns, casefold=True), 1),
        ("Aho–Corasick: quét văn bản 20 000 ký tự", lambda: ac.find_all(text), 1),
        (f"Hopcroft: |Q| = {dfa.n_states}", lambda: minimize(dfa), 1),
        ("Bloom: một truy vấn (n = 10⁷)", lambda: [k in bloom for k in keys], len(keys)),
        ("Markov: chi phí một mật khẩu", lambda: [mm.cost_int(p, mat) for p in pws], len(pws)),
        ("mẫu mở khóa: DP cả 9 độ dài", lambda: patterns_by_length(9), 1),
    ]
    env = {"cpu_count": os.cpu_count(), "platform": platform.platform(), "python": platform.python_version(), "numpy": np.__version__}
    rows = {name: measure(fn, per) for name, fn, per in cases}
    (ROOT / "reports" / "bench_modules.json").write_text(json.dumps({"env": env, "repeats": REPEATS, "cases": rows}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md = ["# Benchmark các mô-đun (R8)", "", f"Máy: {env['cpu_count']} lõi, {env['platform']}, Python {env['python']}. Mỗi ca {REPEATS} lần sau 2 lần chạy nóng.",
          "Sinh bởi `scripts/bench_new.py`. Phần đếm chính sách xem `bench_counting.md`; độ trễ trong trình duyệt xem `n3_browser.md`.", "",
          "| Ca | trung vị | IQR | min–max |", "|---|---:|---:|---:|"]
    for name, r in rows.items():
        md.append(f"| {name} | {r['median_ms']:.4g} ms | {r['iqr_ms']:.3g} ms | {r['min_ms']:.4g}–{r['max_ms']:.4g} ms |")
    (ROOT / "reports" / "bench_modules.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
