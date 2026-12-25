"""Thống kê cho N2: hạng trung bình, tương quan Spearman, khoảng tin cậy (bootstrap và Fisher z) — tự cài đặt."""

from __future__ import annotations

import math

import numpy as np


def rank_average(x: np.ndarray) -> np.ndarray:
    """Hạng 1..n, các giá trị bằng nhau nhận hạng trung bình."""
    x = np.asarray(x, dtype=np.float64)
    order = np.argsort(x, kind="stable")
    sx = x[order]
    ranks = np.empty(len(x), dtype=np.float64)
    boundaries = np.flatnonzero(np.diff(sx) != 0) + 1
    starts = np.concatenate(([0], boundaries))
    ends = np.concatenate((boundaries, [len(x)]))
    avg = (starts + ends + 1) / 2.0  # trung bình của hạng starts+1 .. ends
    ranks[order] = np.repeat(avg, ends - starts)
    return ranks


def pearson(a: np.ndarray, b: np.ndarray) -> float:
    a = a - a.mean()
    b = b - b.mean()
    den = math.sqrt(float((a * a).sum()) * float((b * b).sum()))
    return float((a * b).sum() / den) if den else float("nan")


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    """ρ_S = tương quan Pearson của các hạng trung bình."""
    return pearson(rank_average(x), rank_average(y))


def spearman_ci_bootstrap(x: np.ndarray, y: np.ndarray, *, reps: int = 400, seed: int = 1, alpha: float = 0.05) -> tuple[float, float]:
    """Khoảng tin cậy percentile bằng bootstrap theo cặp (mẫu lại có hoàn lại các cặp)."""
    rng = np.random.default_rng(seed)
    n = len(x)
    vals = np.empty(reps)
    for r in range(reps):
        idx = rng.integers(0, n, n)
        vals[r] = spearman(x[idx], y[idx])
    return float(np.quantile(vals, alpha / 2)), float(np.quantile(vals, 1 - alpha / 2))


def spearman_ci_fisher(rho: float, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Khoảng tin cậy Fisher z với sai số chuẩn Bonett–Wright √((1+ρ²/2)/(n−3)) (giả thiết xấp xỉ chuẩn hai biến)."""
    zr = math.atanh(rho)
    se = math.sqrt((1 + rho * rho / 2) / (n - 3))
    return math.tanh(zr - z * se), math.tanh(zr + z * se)
