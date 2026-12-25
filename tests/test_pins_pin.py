"""F7: đếm PIN bằng mô-đun đếm của nhóm, đối chứng vét cạn."""

from __future__ import annotations

from itertools import product
from math import perm

from passaudit.pins.pin import (
    COMMON_FORBIDDEN, count_distinct_digit_pins, count_pins, date_pins_4, pin_policy, pin_stats,
)


def brute(length: int, max_run, forbidden) -> int:
    pol = pin_policy(length, max_run=max_run, forbidden=forbidden)
    return sum(1 for t in product("0123456789", repeat=length) if pol.is_valid("".join(t)))


def test_counts_match_bruteforce():
    for l in (1, 2, 3, 4):
        for mr, fb in ((None, ()), (1, ()), (2, ()), (2, ("12", "00")), (None, ("1234", "4321")), (3, COMMON_FORBIDDEN)):
            assert count_pins(l, max_run=mr, forbidden=fb) == brute(l, mr, fb), (l, mr, fb)
    assert count_pins(5, max_run=2, forbidden=("1234",)) == brute(5, 2, ("1234",))


def test_closed_forms():
    assert count_pins(6) == 10**6
    assert [count_distinct_digit_pins(l) for l in range(0, 12)] == [perm(10, l) if l <= 10 else 0 for l in range(0, 12)]
    assert count_pins(4, max_run=1) == 10 * 9**3  # không có hai chữ số liền kề giống nhau
    assert count_pins(4, max_run=2) == 10_000 - 190


def test_date_pins_and_stats():
    assert len(date_pins_4()) == 366 + 366 - 144  # DDMM ∪ MMDD, giao = ngày và tháng ≤ 12: 144
    rows = pin_stats((4, 5))
    assert rows[0]["total"] == "10000" and rows[0]["distinct_digits"] == "5040"
    assert int(rows[1]["max_run_2_no_common"]) < int(rows[1]["max_run_2"]) < 10**5
