"""Giá trị chính xác của mô-đun PIN/mẫu mở khóa (bổ sung sau kiểm thử đột biến)."""

from __future__ import annotations

import pytest

from passaudit.pins import patterns as P
from passaudit.pins import pin as N


def test_between_and_skip_table_exactly():
    pairs = {(0, 2): 1, (0, 6): 3, (2, 8): 5, (6, 8): 7, (0, 8): 4, (2, 6): 4, (1, 7): 4, (3, 5): 4}
    for a in range(9):
        for b in range(9):
            want = pairs.get((a, b), pairs.get((b, a)))
            assert P.between(a, b) == want, (a, b)
            assert P.SKIP[a][b] == (-1 if want is None else want)


def test_step_and_validity_rules():
    assert not P.valid_step(1 << 0, 0, 0) and not P.valid_step(1 << 0 | 1 << 1, 0, 1)
    assert not P.valid_step(1 << 0, 0, 2) and P.valid_step(1 << 0 | 1 << 1, 0, 2)
    assert P.is_valid_pattern([4]) and P.is_valid_pattern([1, 0, 2]) and not P.is_valid_pattern([0, 2])
    for bad in ([], [9], [-1], [0, 0], [0, 1, 0]):
        assert not P.is_valid_pattern(bad)


def test_start_class_and_totals_boundaries():
    assert [P.start_class(p) for p in range(9)] == ["góc", "cạnh", "góc", "cạnh", "tâm", "cạnh", "góc", "cạnh", "góc"]
    by = P.patterns_by_length(9)
    assert by[1] == 9 and len(by) == 9 and len(P.patterns_by_length(3)) == 3
    assert P.total_patterns() == 389112 and P.total_patterns(1, 9) == 389497 and P.total_patterns(9, 9) == 140704
    assert P.total_patterns(-5, 99) == 389497 and P.total_patterns(5, 4) == 0
    assert [P.count_patterns_dp(n) for n in (0, 1, 2, 9, 10)] == [0, 9, 56, 140704, 0]
    assert P.patterns_by_start(9)[4][2] == 8 and P.patterns_by_start(9)[0][2] == 5
    assert sum(row[4] for row in P.patterns_by_start(4).values()) == 1624
    byc = P.patterns_by_start_class(4)
    assert set(byc) == {"góc", "cạnh", "tâm"} and byc["góc"][4] == 616 and byc["cạnh"][4] == 752 and byc["tâm"][4] == 256
    assert sum(1 for _ in P.enumerate_patterns(2)) == 56


def test_pin_counts_and_stats_exact():
    assert N.count_pins(4) == 10000 and N.count_pins(4, max_run=1) == 7290 and N.count_pins(4, max_run=2) == 9810
    assert N.count_pins(4, forbidden=("1234",)) == 9999
    pol = N.pin_policy(4, max_run=2, forbidden=("12",))
    assert (pol.min_length, pol.max_length, pol.max_run, pol.forbidden) == (4, 4, 2, ("12",))
    assert [N.count_distinct_digit_pins(n) for n in (0, 1, 4, 10, 11, -1)] == [1, 10, 5040, 3628800, 0, 0]
    d = N.date_pins_4()
    assert len(d) == 588 and {"2902", "0229", "3112", "1231", "0101"} <= d
    assert not ({"3002", "3104", "0000", "1300"} & d)
    rows = N.pin_stats()
    assert [r["length"] for r in rows] == [4, 5, 6, 7, 8]
    r4 = rows[0]
    assert (r4["total"], r4["max_run_2"], r4["max_run_2_no_common"], r4["distinct_digits"]) == ("10000", "9810", "9805", "5040")
    assert r4["fraction_excluded_by_common_rules"] == pytest.approx(0.0195)
    assert N.pin_stats((4,)) == [r4]
    assert len(N.COMMON_FORBIDDEN) == 16
