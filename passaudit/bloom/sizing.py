"""Chọn tham số (m, k) cho n khoá với giới hạn kích thước tệp (F6/N3)."""

from __future__ import annotations

from dataclasses import dataclass

from .filter import HEADER_SIZE
from .theory import min_fpr_bound, optimal_k, theoretical_fpr


@dataclass(frozen=True)
class Sizing:
    m: int
    k: int
    n: int
    file_bytes: int
    bits_per_item: float
    fpr: float


def max_m_for_bytes(max_file_bytes: int) -> int:
    """m lớn nhất (bội của 8) sao cho tiêu đề + ⌈m/8⌉ ≤ max_file_bytes."""
    return (max_file_bytes - HEADER_SIZE) * 8


def choose(n: int, max_file_bytes: int = 20_000_000) -> Sizing:
    m = max_m_for_bytes(max_file_bytes)
    k = optimal_k(m, n)
    return Sizing(m, k, n, HEADER_SIZE + (m + 7) // 8, m / n, theoretical_fpr(m, k, n))


def table(n: int, byte_limits: tuple[int, ...] = (5_000_000, 10_000_000, 16_000_000, 20_000_000)) -> list[dict[str, float]]:
    rows = []
    for limit in byte_limits:
        s = choose(n, limit)
        rows.append({"file_bytes": s.file_bytes, "m": s.m, "k": s.k, "bits_per_item": s.bits_per_item,
                     "fpr_theory": s.fpr, "fpr_ideal_k_real": min_fpr_bound(n, s.m)})
    return rows
