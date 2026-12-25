"""Lý thuyết xác suất của bộ lọc Bloom (T4): xấp xỉ, giá trị chính xác dưới băm lý tưởng, khoảng tin cậy."""

from __future__ import annotations

import math


def zero_bit_prob(m: int, k: int, n: int) -> float:
    """Xác suất chính xác một bit cố định còn 0 sau n khoá (kn lần ném độc lập): (1 − 1/m)^{kn}."""
    return math.exp(k * n * math.log1p(-1.0 / m))


exact_zero_bit_prob = zero_bit_prob


def theoretical_fpr(m: int, k: int, n: int) -> float:
    """Xấp xỉ kinh điển (1 − e^{−kn/m})^k."""
    return (1.0 - math.exp(-k * n / m)) ** k


def fpr_from_fill(fill: float, k: int) -> float:
    """Nếu đo được tỉ lệ bit bằng 1 là ``fill`` thì FPR (với khoá mới, băm lý tưởng) ≈ fill^k."""
    return fill**k


def optimal_k(m: int, n: int) -> int:
    """k nguyên làm cực tiểu ``theoretical_fpr``; thực ra ≈ (m/n)·ln 2 (so hai số nguyên kề)."""
    k0 = (m / n) * math.log(2)
    cands = {max(1, math.floor(k0)), max(1, math.ceil(k0))}
    return min(cands, key=lambda k: theoretical_fpr(m, k, n))


def exact_fpr_ideal(m: int, k: int, n: int) -> float:
    """FPR kỳ vọng *chính xác* dưới băm ngẫu nhiên lý tưởng: E[(X/m)^k], X = số bit đã đặt sau kn lần ném.

    P(X = j) tính bằng DP trên số lần ném (mỗi lần: rơi vào bit đã đặt với xác suất j/m).
    Chỉ dùng cho m, kn vừa phải (độ phức tạp O(kn · min(m, kn))).
    """
    balls = k * n
    dp = [0.0] * (min(m, balls) + 2)
    dp[0] = 1.0
    for t in range(balls):
        top = min(t + 1, m)
        for j in range(top, -1, -1):
            stay = dp[j] * (j / m)
            come = dp[j - 1] * ((m - j + 1) / m) if j else 0.0
            dp[j] = stay + come
    return sum(p * (j / m) ** k for j, p in enumerate(dp))


def wilson_interval(successes: int, trials: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Khoảng tin cậy Wilson 95 % cho tỉ lệ nhị thức."""
    if trials <= 0:
        raise ValueError("trials phải > 0")
    p = successes / trials
    denom = 1 + z * z / trials
    centre = (p + z * z / (2 * trials)) / denom
    half = z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def min_fpr_bound(n: int, m: int) -> float:
    """Giá trị cực tiểu lý thuyết 2^{−(m/n)·ln 2} = (0,6185)^{m/n} (khi k tối ưu, thực số)."""
    return math.pow(2.0, -(m / n) * math.log(2))
