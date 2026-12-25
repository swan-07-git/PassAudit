#!/usr/bin/env python3
"""Benchmark mô-đun đếm (R8, N1): trung vị + khoảng tứ phân vị, cấu hình máy, profiler, trước/sau tối ưu.

Chạy:  python scripts/bench_counting.py [--repeats 15] [--profile] [--out reports]
Kết quả: reports/bench_counting.json và reports/bench_counting.md (số liệu do chính mã này tạo ra).
"""

from __future__ import annotations

import argparse
import cProfile
import io
import json
import os
import platform
import pstats
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from passaudit.policy import CharClass, Policy, compile_policy, count_policy, standard_classes  # noqa: E402
from passaudit.policy import automaton  # noqa: E402
from passaudit.policy.counting import count_ie_length, count_ie_naive  # noqa: E402


def machine() -> dict[str, Any]:
    model = "unknown"
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith("model name"):
                model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "cpu_model": model,
        "cpu_count": os.cpu_count(),
    }


def measure(fn: Callable[[], Any], repeats: int, warmup: int = 2) -> dict[str, float]:
    for _ in range(warmup):
        fn()
    ts = []
    for _ in range(repeats):
        t = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t)
    q = statistics.quantiles(ts, n=4, method="inclusive")
    return {"median_s": statistics.median(ts), "q1_s": q[0], "q3_s": q[2], "iqr_s": q[2] - q[0], "min_s": min(ts), "max_s": max(ts), "repeats": repeats}


def ie_all_lengths(fn: Callable[[int, list[int], int], int], total: int, sizes: list[int], hi: int) -> Callable[[], None]:
    return lambda: [fn(total, sizes, l) for l in range(1, hi + 1)] and None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=15)
    ap.add_argument("--profile", action="store_true")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "reports"))
    args = ap.parse_args()
    R = args.repeats

    std4 = Policy(standard_classes(True), 1, 128)
    dfa_run = Policy(standard_classes(True), 1, 128, max_run=2)
    dfa_forb = Policy(standard_classes(True), 1, 128, max_run=2, forbidden=("admin", "password"), casefold=True)
    sizes12 = list(range(1, 13))
    dfa_small = Policy((CharClass("a", "abc"), CharClass("b", "xy")), 0, 0, max_run=2, forbidden=("ab",))

    results: list[dict[str, Any]] = []

    def add(name: str, note: str, fn: Callable[[], Any], **extra: Any) -> dict[str, float]:
        m = measure(fn, R)
        results.append({"case": name, "note": note, **m, **extra})
        return m

    # ---- Ngưỡng N1: ℓ đến 128 dưới 1 giây
    add("ie_4classes_len1-128", "N1: bù trừ đã nhóm, |Σ|=94, 4 lớp bắt buộc, ℓ=1..128", lambda: count_policy(std4), threshold_s=1.0)
    d1 = compile_policy(dfa_run)
    add("dfa_run2_len1-128", "ô-tô-mát tích (4 lớp + max_run=2), DP vectơ", lambda: count_policy(dfa_run), threshold_s=1.0, n_states=d1.n_states, n_edges=d1.n_edges)
    d2 = compile_policy(dfa_forb)
    add("dfa_run2_forbidden_len1-128", "ô-tô-mát tích (+ cấm 'admin','password', casefold), DP vectơ", lambda: count_policy(dfa_forb), threshold_s=1.0, n_states=d2.n_states, n_edges=d2.n_edges)

    # ---- Tối ưu 1: nhóm hệ số theo tổng kích thước (trước/sau)
    total12 = sum(sizes12)
    before = add("ie_naive_12classes_len1-128", "TRƯỚC: duyệt 2^12 tập con cho mỗi ℓ", ie_all_lengths(count_ie_naive, total12, sizes12, 128))
    after = add("ie_grouped_12classes_len1-128", "SAU: hệ số gộp theo tổng kích thước", ie_all_lengths(count_ie_length, total12, sizes12, 128))
    results[-1]["speedup_vs_before"] = before["median_s"] / after["median_s"]

    # ---- Tối ưu 2: gộp cung song song (trước/sau)
    unmerged = add("dfa_forward_unmerged", "Gộp cung song song — TRƯỚC: duyệt cung chưa gộp (ℓ≤128)", lambda: automaton.forward_counts(d2, 128, merged=False), n_edges_unmerged=sum(len(e) for e in d2.edges))
    merged = add("dfa_forward_merged", "Gộp cung song song — SAU: ma trận chuyển thưa đã gộp", lambda: automaton.forward_counts(d2, 128, merged=True), n_edges=d2.n_edges)
    results[-1]["speedup_vs_before"] = unmerged["median_s"] / merged["median_s"]
    results[-1]["negligible"] = results[-1]["speedup_vs_before"] < 1.2

    # ---- DP vectơ vs lũy thừa nhanh ma trận (điểm giao)
    ds = compile_policy(dfa_small)
    for l in (128, 1024):
        a = add(f"dp_single_l{l}", f"DP vectơ cho N({l}), |Q|={ds.n_states}", lambda l=l: automaton.forward_counts(ds, l)[l])
        b = add(f"matpow_single_l{l}", f"lũy thừa nhanh ma trận cho N({l}), |Q|={ds.n_states}", lambda l=l: automaton.count_matpow(ds, l))
        results[-1]["matpow_over_dp"] = b["median_s"] / a["median_s"]

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    payload = {"machine": machine(), "repeats": R, "results": results}
    (out / "bench_counting.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False))

    lines = [
        "# Benchmark mô-đun đếm chính sách",
        "",
        f"Cấu hình: {payload['machine']['cpu_model']} · {payload['machine']['cpu_count']} lõi · Python {payload['machine']['python']} · {payload['machine']['platform']}",
        f"Mỗi ca lặp {R} lần (sau 2 lần chạy nóng); báo cáo trung vị và khoảng tứ phân vị (IQR). Số liệu do `scripts/bench_counting.py` tạo ra.",
        "",
        "| Ca | Trung vị | IQR | Min–Max | Ghi chú |",
        "|---|---:|---:|---:|---|",
    ]
    for r in results:
        extra = []
        if "n_states" in r:
            extra.append(f"|Q|={r['n_states']}, |E|={r['n_edges']}")
        if "speedup_vs_before" in r:
            sp = r["speedup_vs_before"]
            extra.append(f"nhanh hơn {sp:.2f}× — không đáng kể, KHÔNG tính là tối ưu" if r.get("negligible") else f"**nhanh hơn {sp:.1f}×**")
        if "matpow_over_dp" in r:
            extra.append(f"matpow/DP = {r['matpow_over_dp']:.1f}×")
        if "threshold_s" in r:
            extra.append(f"ngưỡng < {r['threshold_s']} s: {'ĐẠT' if r['median_s'] < r['threshold_s'] else 'KHÔNG ĐẠT'}")
        lines.append(
            f"| `{r['case']}` | {r['median_s'] * 1e3:.3f} ms | {r['iqr_s'] * 1e3:.3f} ms | {r['min_s'] * 1e3:.2f}–{r['max_s'] * 1e3:.2f} ms | {r['note']}"
            + (" · " + "; ".join(extra) if extra else "")
            + " |"
        )

    if args.profile:
        def prof(title: str, fn: Callable[[], Any]) -> None:
            pr = cProfile.Profile()
            pr.enable()
            fn()
            pr.disable()
            buf = io.StringIO()
            pstats.Stats(pr, stream=buf).sort_stats("tottime").print_stats(6)
            lines.extend(["", f"## Profiler (cProfile, sắp theo tottime) — {title}", "", "```", buf.getvalue().strip(), "```"])

        prof("ca `ie_naive_12classes` (căn cứ chọn tối ưu hệ số bù trừ)", ie_all_lengths(count_ie_naive, total12, sizes12, 128))
        prof("ca `dfa_run2_forbidden_len1-128`", lambda: count_policy(dfa_forb))
    (out / "bench_counting.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
