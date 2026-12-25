"""Mẫu mở khóa Android 3×3 (F7, T6): đếm bằng quy hoạch động trên (tập điểm đã dùng, điểm cuối).

Quy tắc hình thức (M1). Lưới điểm 0..8, điểm p = (hàng p//3, cột p%3). Một *mẫu* độ dài ℓ là dãy (p_1..p_ℓ) các
điểm phân biệt sao cho với mọi bước (a→b): *mọi điểm nguyên nằm giữa a và b trên đoạn thẳng ab* đã xuất hiện
trước đó trong mẫu. (Đoạn nối hai điểm kề nhau, hoặc hai điểm như 0→5 hay 1→8, không chứa điểm nguyên ở giữa nên
luôn đi được. Đúng 8 cặp (không kể thứ tự) bị ràng buộc: 0–2 (qua 1), 0–6 (qua 3), 2–8 (qua 5), 6–8 (qua 7),
và 0–8, 2–6, 1–7, 3–5 (đều qua tâm 4); bảng ``SKIP`` được suy ra từ hình học, không gõ tay.)
Độ dài hợp lệ của khoá mở khoá Android: 4..9 (tổng chuẩn 389 112).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from math import gcd

__all__ = [
    "SKIP", "between", "valid_step", "is_valid_pattern", "count_patterns_dp", "dp_table", "patterns_by_length",
    "total_patterns", "enumerate_patterns", "count_patterns_dfs", "patterns_by_start", "start_class",
    "patterns_by_start_class", "upper_bound_no_jump",
]


def between(a: int, b: int) -> int | None:
    """Điểm nguyên *duy nhất* nằm giữa a và b trên đoạn ab nếu có (trên lưới 3×3 tối đa một), ngược lại None."""
    ra, ca, rb, cb = a // 3, a % 3, b // 3, b % 3
    dr, dc = rb - ra, cb - ca
    g = gcd(abs(dr), abs(dc))
    if g <= 1:
        return None
    return (ra + dr // 2) * 3 + (ca + dc // 2)  # g = 2 ⇒ điểm giữa đoạn


# SKIP[a][b] = điểm bị nhảy qua (hoặc -1): tính từ định nghĩa hình học, không gõ tay.
SKIP: list[list[int]] = [[(-1 if (m := between(a, b)) is None or a == b else m) for b in range(9)] for a in range(9)]


def valid_step(used_mask: int, a: int, b: int) -> bool:
    """Bước a→b hợp lệ khi b chưa dùng và điểm nhảy qua (nếu có) đã dùng."""
    if a == b or used_mask >> b & 1:
        return False
    s = SKIP[a][b]
    return s < 0 or bool(used_mask >> s & 1)


def is_valid_pattern(points: list[int] | tuple[int, ...]) -> bool:
    if not points or any(not 0 <= p <= 8 for p in points) or len(set(points)) != len(points):
        return False
    mask = 1 << points[0]
    for a, b in zip(points, points[1:]):
        if not valid_step(mask, a, b):
            return False
        mask |= 1 << b
    return True


def dp_table(max_len: int = 9) -> list[dict[tuple[int, int], int]]:
    """cnt[ℓ][(mask, last)] = số mẫu độ dài ℓ đã dùng tập ``mask`` và kết thúc ở ``last``.

    DP: cnt[1][({p}, p)] = 1;  cnt[ℓ+1][(mask∪{b}, b)] += cnt[ℓ][(mask, a)] nếu valid_step.
    Số trạng thái ≤ 9·2⁹ = 4608; mỗi trạng thái xét ≤ 9 bước ⇒ O(9·2⁹·9) mỗi tầng.
    """
    layers: list[dict[tuple[int, int], int]] = [{}]
    cur = {(1 << p, p): 1 for p in range(9)}
    layers.append(cur)
    for _ in range(2, max_len + 1):
        nxt: dict[tuple[int, int], int] = {}
        for (mask, a), c in cur.items():
            for b in range(9):
                if valid_step(mask, a, b):
                    key = (mask | 1 << b, b)
                    nxt[key] = nxt.get(key, 0) + c
        layers.append(nxt)
        cur = nxt
    return layers


def patterns_by_length(max_len: int = 9) -> dict[int, int]:
    return {l: sum(layer.values()) for l, layer in enumerate(dp_table(max_len)) if l >= 1}


def count_patterns_dp(length: int) -> int:
    if not 1 <= length <= 9:
        return 0
    return patterns_by_length(length)[length]


def total_patterns(lo: int = 4, hi: int = 9) -> int:
    by = patterns_by_length(9)
    return sum(by[l] for l in range(max(lo, 1), min(hi, 9) + 1))


# ------------------------------------------------------------------ đối chứng độc lập: DFS liệt kê từng mẫu
def enumerate_patterns(length: int) -> Iterator[tuple[int, ...]]:
    """Sinh từng mẫu (tuple điểm) độ dài ``length`` bằng DFS, KHÔNG dùng bảng DP; dùng ``is_valid_pattern`` độc lập."""

    def rec(path: list[int], mask: int) -> Iterator[tuple[int, ...]]:
        if len(path) == length:
            yield tuple(path)
            return
        a = path[-1]
        for b in range(9):
            if mask >> b & 1:
                continue
            s = SKIP[a][b]
            if s >= 0 and not mask >> s & 1:
                continue
            path.append(b)
            yield from rec(path, mask | 1 << b)
            path.pop()

    for p in range(9):
        yield from rec([p], 1 << p)


def count_patterns_dfs(length: int) -> int:
    return sum(1 for _ in enumerate_patterns(length))


# ------------------------------------------------------------------ thống kê cho giao diện
def patterns_by_start(max_len: int = 9) -> dict[int, dict[int, int]]:
    """số mẫu theo (điểm bắt đầu, độ dài), bằng DP lùi từ mọi điểm bắt đầu độc lập."""
    out: dict[int, dict[int, int]] = {}
    for s in range(9):
        cur = {(1 << s, s): 1}
        row = {1: 1}
        for l in range(2, max_len + 1):
            nxt: dict[tuple[int, int], int] = {}
            for (mask, a), c in cur.items():
                for b in range(9):
                    if valid_step(mask, a, b):
                        k = (mask | 1 << b, b)
                        nxt[k] = nxt.get(k, 0) + c
            row[l] = sum(nxt.values())
            cur = nxt
        out[s] = row
    return out


def start_class(p: int) -> str:
    return "tâm" if p == 4 else ("góc" if p in (0, 2, 6, 8) else "cạnh")


def patterns_by_start_class(max_len: int = 9) -> dict[str, dict[int, int]]:
    by = patterns_by_start(max_len)
    res: dict[str, dict[int, int]] = {}
    for p, row in by.items():
        cls = res.setdefault(start_class(p), {l: 0 for l in row})
        for l, c in row.items():
            cls[l] += c
    return res


def upper_bound_no_jump(length: int) -> int:
    """Cận trên khi bỏ quy tắc nhảy qua điểm: số dãy ℓ điểm phân biệt 9!/(9−ℓ)!."""
    r = 1
    for i in range(length):
        r *= 9 - i
    return r


@dataclass(frozen=True)
class PatternStats:
    by_length: dict[int, int]
    total_4_9: int
    by_start_class: dict[str, dict[int, int]]
