"""N1: số mật khẩu với ℓ đến 128 tính trong dưới 1 giây (kiểm tra ngưỡng; benchmark đầy đủ ở scripts/bench_counting.py)."""

from __future__ import annotations

import time

import pytest

from passaudit.policy import CharClass, Policy, count_policy, standard_classes


def timed(p: Policy, **kw):
    t = time.perf_counter()
    r = count_policy(p, **kw)
    return r, time.perf_counter() - t


@pytest.mark.parametrize(
    "p",
    [
        Policy(standard_classes(True), 0, 128),
        Policy(standard_classes(False), 1, 128),
        Policy(tuple(CharClass(f"c{i}", chr(0x4E00 + 20 * i) + "".join(chr(0x4E00 + 20 * i + j) for j in range(1, 1 + i))) for i in range(12)), 1, 128),
    ],
    ids=["4-lop-bat-buoc", "chi-do-dai", "12-lop-kich-thuoc-khac-nhau"],
)
def test_ie_length_up_to_128_under_one_second(p):
    r, dt = timed(p)
    assert r.method == "ie" and max(r.by_length) == 128 and dt < 1.0


def test_dfa_length_up_to_128_under_one_second():
    p = Policy(standard_classes(True), 1, 128, max_run=2, forbidden=("admin", "password"), casefold=True)
    r, dt = timed(p)
    assert r.method == "dfa" and max(r.by_length) == 128
    assert dt < 1.0, f"DFA ℓ≤128 mất {dt:.2f}s"


def test_total_is_large_exact_integer():
    r = count_policy(Policy(standard_classes(True), 1, 128))
    assert r.total > 94**127 // 2 and isinstance(r.total, int)
    assert 800 < r.entropy_bits < 840
