"""F2 (so sánh chính sách, thời gian vét cạn) và T1 (mức giảm do bắt buộc lớp ký tự)."""

from __future__ import annotations

import math
from fractions import Fraction

import pytest

from passaudit.policy import (
    CharClass,
    Policy,
    PolicyError,
    compare_policies,
    count_policy,
    estimate_bruteforce_time,
    reduction_report,
    standard_classes,
)
from passaudit.policy.compare import format_duration, sci


# --------------------------------------------------- thời gian vét cạn: tốc độ & không gian đã biết
def test_known_space_and_rate():
    t = estimate_bruteforce_time(10**6, 10**6)
    assert t.worst_seconds == 1
    assert t.expected_seconds == Fraction(10**6 + 1, 2 * 10**6)
    t2 = estimate_bruteforce_time(36**6, 1000)  # 2 176 782 336 khả năng, 1000 lần/giây
    assert t2.worst_seconds == Fraction(36**6, 1000)
    assert t2.worst_human.endswith("ngày") and t2.worst_human.startswith("25.2")  # ≈ 25,19 ngày
    one_year = estimate_bruteforce_time(31_557_600, 1)
    assert one_year.worst_human == "1 năm"


def test_zero_space_and_bad_rate():
    assert estimate_bruteforce_time(0, 5).worst_seconds == 0 and estimate_bruteforce_time(0, 5).expected_human == "0 giây"
    for bad in (0, -1, float("nan"), float("inf"), "x", None):
        with pytest.raises(PolicyError):
            estimate_bruteforce_time(10, bad)  # type: ignore[arg-type]
    with pytest.raises(PolicyError):
        estimate_bruteforce_time(-1, 1)


def test_exact_arithmetic_for_huge_space():
    n = 94**128  # ≈ 10^252, vượt tầm float khi nhân với số lớn
    t = estimate_bruteforce_time(n, 1e12)
    assert t.worst_seconds == Fraction(n) / Fraction(1e12)
    assert t.worst_sci_seconds.endswith("×10^240") and "tuổi vũ trụ" in t.worst_human


@pytest.mark.parametrize(
    "sec,expected",
    [
        (Fraction(1, 2_000_000), "0.5 µs"),
        (Fraction(1, 4), "250 ms"),
        (Fraction(90), "1.5 phút"),
        (Fraction(7200), "2 giờ"),
        (Fraction(2 * 86_400), "2 ngày"),
    ],
)
def test_format_duration_units(sec, expected):
    assert format_duration(sec) == expected


def test_format_duration_years_never_use_exponent_notation_below_a_million():
    s = format_duration(Fraction(31_557_600 * 533_005))
    assert "e+" not in s and s.startswith("533") and s.endswith("năm")
    with pytest.raises(ValueError):
        format_duration(Fraction(-1))


def test_sci_formatting():
    assert sci(0) == "0" and sci(12345) == "1.2345×10^4" and sci(Fraction(1, 1000)) == "1.0000×10^-3"


# --------------------------------------------------------------------- so sánh hai chính sách
def test_compare_policies_basic():
    a = Policy(standard_classes(False), 8, 8)  # chỉ độ dài
    b = Policy(standard_classes(True), 8, 8)  # đủ 4 lớp
    c = compare_policies(a, b, 1e10)
    assert c.stronger == "A" and c.a.total == 94**8 > c.b.total
    assert c.delta_bits == pytest.approx(math.log2(c.a.total) - math.log2(c.b.total)) and c.delta_bits > 1
    assert c.log2_ratio == pytest.approx(c.delta_bits)
    assert c.time_a.worst_seconds > c.time_b.worst_seconds
    assert [r.length for r in c.rows] == [8]
    swapped = compare_policies(b, a, 1e10)
    assert swapped.stronger == "B" and swapped.delta_bits == pytest.approx(-c.delta_bits)


def test_compare_equal_and_empty():
    p = Policy(standard_classes(), 8, 8)
    c = compare_policies(p, p, 1e9)
    assert c.stronger == "equal" and c.delta_bits == 0 and c.ratio_sci == "1.0000×10^0"
    dead = Policy((CharClass("a", "a"), CharClass("b", "b")), 1, 1)
    d = compare_policies(p, dead, 1e9)
    assert d.stronger == "A" and d.delta_bits is None and d.ratio_sci is None


def test_compare_different_length_ranges_union_rows():
    a = Policy(standard_classes(), 6, 8)
    b = Policy(standard_classes(), 8, 10)
    c = compare_policies(a, b, 1)
    assert [r.length for r in c.rows] == [6, 7, 8, 9, 10]
    assert c.rows[0].count_b == 0 and c.rows[-1].count_a == 0


# ------------------------------------------------------------------------- T1: lượng hoá mức giảm
def test_reduction_report_bounds_and_strictness():
    p = Policy(standard_classes(), 1, 40)
    rows = reduction_report(p)
    for r in rows:
        assert r.baseline == 94**r.length and r.lost == r.baseline - r.count
        assert r.lower_bound <= r.lost_fraction <= r.upper_bound  # cận Bonferroni (docs/proofs.md §1.3)
        assert r.lost > 0  # giảm thực sự với mọi ℓ ≥ 1 (Định lý 2)
    assert rows[0].count == 0 and rows[0].lost_fraction == 1  # ℓ = 1 < 4 lớp: không mật khẩu nào hợp lệ
    # ℓ = 4 là độ dài nhỏ nhất có mật khẩu hợp lệ; từ đó mức giảm tương đối giảm ngặt về 0
    fr = [r.lost_fraction for r in rows if r.length >= 4]
    assert all(x > y for x, y in zip(fr, fr[1:]))
    assert rows[-1].lost_fraction < Fraction(2, 100)  # ≈ (84/94)^40 ≈ 1,1 %


def test_reduction_known_numbers_len8():
    row = reduction_report(Policy(standard_classes(), 8, 8))[0]
    assert row.baseline == 94**8 and row.count == 2_807_657_387_458_560
    assert float(row.lost_fraction) == pytest.approx(0.5394, abs=5e-4)
    assert row.bits_lost == pytest.approx(math.log2(94**8 / 2_807_657_387_458_560))


def test_no_reduction_when_single_required_class_is_whole_alphabet():
    p = Policy((CharClass("all", "abc"),), 1, 5)
    assert all(r.lost == 0 for r in reduction_report(p))
    none_required = Policy(standard_classes(False), 4, 6)
    assert all(r.lost == 0 and r.lower_bound == 0 == r.upper_bound for r in reduction_report(none_required))


def test_reduction_ignores_run_and_forbidden():
    a = Policy(standard_classes(), 8, 10)
    b = Policy(standard_classes(), 8, 10, max_run=1, forbidden=("abc",))
    assert reduction_report(a) == reduction_report(b)
    assert count_policy(b).total < count_policy(a).total
