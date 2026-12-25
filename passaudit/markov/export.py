"""Xuất mô hình Markov bậc 2 và bảng xếp hạng Monte Carlo cho trình duyệt (định dạng: docs/MARKOV_FORMAT.md)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from .model import MarkovModel
from .montecarlo import MonteCarloEstimator

LOG10_2 = math.log10(2.0)


def build_rank_table(est: MonteCarloEstimator, knots: int = 2000) -> dict[str, object]:
    """Các nút (chi phí nguyên, log10 Ĝ) cách đều theo chi phí giữa chi phí nhỏ nhất và lớn nhất của mẫu."""
    lo = int(math.floor(est.nlp[0] * 256))
    hi = int(math.ceil(est.nlp[-1] * 256))
    cs = np.unique(np.linspace(lo, hi, knots).round().astype(np.int64))
    vals = []
    for c in cs:
        g = est.guesses_from_nlp(float(c) / 256.0)
        vals.append(round(math.log10(max(g, 1.0)), 4))
    # đơn điệu không giảm (Ĝ là hàm bậc thang không giảm theo cost; làm tròn không phá vỡ điều đó)
    return {"cost_unit_bits": 1 / 256, "n_samples": est.n_total, "n_kept": int(len(est.nlp)),
            "costs": [int(c) for c in cs], "log10_guesses": vals}


def guesses_log10_from_table(table: dict[str, object], cost: int) -> float:
    """Tra bảng (bản tham chiếu cho TypeScript): nội suy tuyến tính log10 theo chi phí, chặn bởi cận 2^{cost/256}."""
    costs: list[int] = table["costs"]  # type: ignore[assignment]
    vals: list[float] = table["log10_guesses"]  # type: ignore[assignment]
    cap = cost * LOG10_2 / 256
    if cost <= costs[0]:
        v = vals[0]
    elif cost >= costs[-1]:
        v = vals[-1] + (cost - costs[-1]) * LOG10_2 / 256
    else:
        lo, hi = 0, len(costs) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if costs[mid] <= cost:
                lo = mid
            else:
                hi = mid
        t = (cost - costs[lo]) / (costs[hi] - costs[lo])
        v = vals[lo] + t * (vals[hi] - vals[lo])
    return max(0.0, min(v, cap))


def write_browser_files(model: MarkovModel, est: MonteCarloEstimator, out_dir: Path) -> dict[str, object]:
    if model.order != 2:
        raise ValueError("định dạng trình duyệt cố định bậc 2")
    out_dir.mkdir(parents=True, exist_ok=True)
    mat = model.cost_matrix()  # (A², A) uint16, ctx_id = c_{t−1} + A·c_{t−2}
    (out_dir / "markov_model.bin").write_bytes(mat.astype("<u2").tobytes())
    table = build_rank_table(est)
    meta = {"order": 2, "alphabet": model.alphabet, "A": model.A, "end_index": model.END, "unknown_cost": 16 * 256,
            "ctx_id": "ctx = idx(c_{t-1}) + A*idx(c_{t-2}); lịch sử thiếu được đệm bằng end_index",
            "matrix_shape": [model.A**2, model.A], "dtype": "uint16 little-endian, hàng chính (ctx, c)"}
    table["model"] = meta
    (out_dir / "markov_rank_table.json").write_text(json.dumps(table, separators=(",", ":")) + "\n", encoding="utf-8")
    return table
