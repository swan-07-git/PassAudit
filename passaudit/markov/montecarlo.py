"""Ước lượng số lần đoán bằng Monte Carlo (Dell'Amico & Filippone, 2015) trên mô hình Markov (T5).

Đối tượng ước lượng: với kẻ tấn công thử mật khẩu theo thứ tự xác suất giảm dần, số lần đoán trước khi chạm x là
    G(x) = #{ y : p(y) > p(x) }   (đồng hạng tính về phía có lợi cho người dùng, xem docs/proofs_markov.md).
Ước lượng: lấy Y_1..Y_N i.i.d. ~ p; Ĝ(x) = (1/N) Σ_i 1{p(Y_i) > p(x)} / p(Y_i).
Không chệch (E[Ĝ] = Σ_y p(y)·1{p(y)>p(x)}/p(y) = G(x)); phương sai Var Ĝ = (1/N)·Var_p[1{p(Y)>p(x)}/p(Y)].
Với giới hạn độ dài L: mẫu có |Y| > L đóng góp 0, và Ĝ không chệch cho G_L(x) = #{y : |y| ≤ L, p(y) > p(x)}.
"""

from __future__ import annotations

import bisect
import math
import random
from dataclasses import dataclass

import numpy as np

from .model import MarkovModel


@dataclass(frozen=True)
class Estimate:
    guesses: float
    stderr: float  # sai số chuẩn ước lượng bằng độ lệch mẫu của các số hạng
    ci95: tuple[float, float]


class MonteCarloEstimator:
    """Bảng N mẫu đã sắp theo −log2 p tăng dần cùng tổng tích luỹ của 1/(N p) (tìm nhị phân cho mỗi truy vấn)."""

    def __init__(self, neg_log2p: np.ndarray, n_total: int) -> None:
        order = np.argsort(neg_log2p, kind="stable")
        self.nlp = np.asarray(neg_log2p, dtype=np.float64)[order]  # −log2 p_i tăng dần (p giảm dần)
        self.n_total = int(n_total)  # N, kể cả mẫu bị loại vì quá dài
        w = np.exp2(self.nlp) / self.n_total  # 1/(N p_i)
        self.cum = np.concatenate(([0.0], np.cumsum(w)))
        self.cum2 = np.concatenate(([0.0], np.cumsum(w * w * self.n_total)))  # (1/N) Σ (1/p_i)²: ước lượng E[Z²]

    @classmethod
    def from_model(cls, model: MarkovModel, n: int, seed: int, max_len: int = 64) -> "MonteCarloEstimator":
        rng = random.Random(seed)
        vals: list[float] = []
        for _ in range(n):
            s, lp = model.sample(rng, max_len)
            if s is not None:
                vals.append(-lp)
        return cls(np.array(vals, dtype=np.float64), n)

    def guesses_from_nlp(self, nlp_x: float) -> float:
        """Ĝ cho một mật khẩu có −log2 p(x) = nlp_x: các mẫu có p_i > p(x) ⇔ −log2 p_i < nlp_x."""
        k = int(np.searchsorted(self.nlp, nlp_x, side="left"))
        return float(self.cum[k])

    def estimate(self, nlp_x: float) -> Estimate:
        k = int(np.searchsorted(self.nlp, nlp_x, side="left"))
        g = float(self.cum[k])
        n = self.n_total
        # Var ≈ (1/N)·( (1/N) Σ_{i≤k} (1/p_i)² − Ĝ² )
        mean_sq = float(self.cum2[k])  # (1/N) Σ_{i≤k} (1/p_i)² = ước lượng E[Z²]
        var = max(mean_sq - g * g, 0.0) / n
        se = math.sqrt(var)
        return Estimate(g, se, (max(g - 1.96 * se, 0.0), g + 1.96 * se))

    def guesses(self, model: MarkovModel, password: str) -> float:
        return self.guesses_from_nlp(-model.log2_prob(password))
