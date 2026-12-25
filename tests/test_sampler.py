"""F4/T3: sinh đều theo số đếm; χ² (N1); so sánh với lấy mẫu loại bỏ."""

from __future__ import annotations

import random
from collections import Counter
from fractions import Fraction

import pytest

from passaudit.policy import (
    CharClass,
    ComplexityError,
    EmptyPolicyError,
    Policy,
    RejectionSampler,
    UniformSampler,
    count_policy,
    expected_rejection_trials,
    standard_classes,
)
from passaudit.policy import bruteforce
from passaudit.policy.stats import chi_square_from_samples, chi_square_uniformity

P_CLASS = Policy((CharClass("lo", "ab"), CharClass("dg", "12"), CharClass("sy", "#")), 2, 5)  # chỉ lớp bắt buộc
P_RUN = Policy((CharClass("lo", "abc"), CharClass("dg", "12")), 0, 5, max_run=1)  # kiểm cung OTHER/SAME
P_MIXED = Policy((CharClass("lo", "abc"), CharClass("up", "AB"), CharClass("dg", "1")), 2, 5, max_run=2, forbidden=("ab", "B1"), casefold=True)
P_LEN0 = Policy((CharClass("a", "xy", False),), 0, 3)


@pytest.mark.slow
@pytest.mark.parametrize("p", [P_CLASS, P_RUN, P_MIXED, P_LEN0], ids=["class", "run", "mixed", "len0"])
def test_chi_square_uniformity_passes(p):
    for seed in (1, 2, 3):
        r = chi_square_uniformity(p, seed=seed)
        assert r.invalid_samples == 0
        assert r.n_valid == count_policy(p).total <= 10_000
        assert r.min_expected >= 5  # điều kiện áp dụng χ²
        assert r.p_value > 0.001, (seed, r)


class BiasedSampler:
    """Đối chứng âm: chọn độ dài *đều* thay vì tỉ lệ N(ℓ) ⇒ KHÔNG đều trên L(P). χ² phải bác bỏ."""

    def __init__(self, policy: Policy, rng: random.Random) -> None:
        self.inner = UniformSampler(policy, rng)
        self.rng, self.policy = rng, policy
        self.by_len: dict[int, list[str]] = {}
        for s in bruteforce.enumerate_valid(policy):
            self.by_len.setdefault(len(s), []).append(s)

    def sample(self) -> str:
        l = self.rng.choice(sorted(self.by_len))
        return self.rng.choice(self.by_len[l])


@pytest.mark.slow
def test_chi_square_detects_biased_sampler():
    r = chi_square_uniformity(P_CLASS, seed=5, sampler_factory=BiasedSampler)
    assert r.p_value < 1e-6


def test_samples_always_valid_and_in_range():
    rng = random.Random(99)
    for p in (P_CLASS, P_RUN, P_MIXED, P_LEN0, Policy(standard_classes(), 8, 20, max_run=2, forbidden=("admin",), casefold=True)):
        s = UniformSampler(p, rng)
        for x in s.sample_many(300):
            assert p.is_valid(x), (p, x)


def test_seed_reproducible_and_system_rng_default():
    a = UniformSampler(P_MIXED, random.Random(42)).sample_many(30)
    b = UniformSampler(P_MIXED, random.Random(42)).sample_many(30)
    c = UniformSampler(P_MIXED, random.Random(43)).sample_many(30)
    assert a == b and a != c
    d = UniformSampler(P_MIXED)  # mặc định secrets.SystemRandom
    assert P_MIXED.is_valid(d.sample())


def test_total_matches_count_and_empty_string_is_reachable():
    s = UniformSampler(P_LEN0, random.Random(1))
    assert s.total == count_policy(P_LEN0).total == 1 + 2 + 4 + 8
    got = Counter(s.sample_many(15_000))
    assert got[""] > 0 and set(got) == set(bruteforce.enumerate_valid(P_LEN0))


def test_empty_policy_and_complexity_guard():
    with pytest.raises(EmptyPolicyError):
        UniformSampler(Policy((CharClass("a", "a"),), 1, 3, forbidden=("a",)))
    with pytest.raises(ComplexityError):
        UniformSampler(Policy(standard_classes(), 1, 128, max_run=2), max_cells=1000)


def test_length_distribution_proportional_to_counts():
    """Bước 2 của thuật toán: P(độ dài = ℓ) = N(ℓ)/ΣN."""
    p = Policy((CharClass("a", "ab"), CharClass("b", "cd")), 2, 6)
    by = count_policy(p).by_length
    tot = sum(by.values())
    s = UniformSampler(p, random.Random(8))
    n = 40_000
    cnt = Counter(len(x) for x in s.sample_many(n))
    for l, c in by.items():
        assert cnt[l] / n == pytest.approx(c / tot, abs=0.012)


# ---------------------------------------------------------------- lấy mẫu loại bỏ (so sánh)
def test_rejection_sampler_valid_and_expected_trials():
    p = Policy((CharClass("lo", "ab"), CharClass("dg", "12")), 2, 3)
    exp = expected_rejection_trials(p)
    assert exp == Fraction(sum(4**l for l in (2, 3)), count_policy(p).total)
    rs = RejectionSampler(p, random.Random(3))
    trials = []
    for _ in range(6000):
        assert p.is_valid(rs.sample())
        trials.append(rs.last_trials)
    assert sum(trials) / len(trials) == pytest.approx(float(exp), rel=0.06)


def test_rejection_much_costlier_for_strict_policy():
    strict = Policy(standard_classes(), 8, 8)
    loose_exp = expected_rejection_trials(strict)
    assert loose_exp is not None and 2 < float(loose_exp) < 3  # ≈ 2,17: 94^8 / N(8)
    tight = Policy(tuple(CharClass(f"c{i}", chr(97 + i)) for i in range(8)), 8, 8)  # 8 lớp, mỗi ký tự 1 lớp ⇒ hoán vị
    assert float(expected_rejection_trials(tight)) == pytest.approx(8**8 / 40320)  # 8!


def test_rejection_gives_up_and_unsatisfiable():
    p = Policy((CharClass("a", "a"), CharClass("b", "b")), 1, 1)  # cần đủ 2 lớp nhưng độ dài 1
    assert expected_rejection_trials(p) is None
    with pytest.raises(ComplexityError):
        RejectionSampler(p, random.Random(0), max_trials=50).sample()


def test_chi_square_from_samples_guards():
    from passaudit.policy import PolicyError

    with pytest.raises(PolicyError):
        chi_square_from_samples(["x"], ["x"])
    r = chi_square_from_samples(["a", "b"], ["a", "b", "z"])
    assert r.invalid_samples == 1 and r.p_value == 0.0
    big = Policy(standard_classes(), 8, 8)
    with pytest.raises(PolicyError, match="không kiểm định"):
        chi_square_uniformity(Policy((CharClass("a", "abcdefghij"),), 4, 5), max_valid=100)
    assert big.size == 94
