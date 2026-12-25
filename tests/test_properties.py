"""R3: kiểm thử thuộc tính (Hypothesis) cho các bất biến toán học đã chứng minh (M2)."""

from __future__ import annotations

import random

from hypothesis import assume, given, strategies as st

from passaudit.policy import CharClass, Policy, UniformSampler, compile_policy, count_policy, reduction_report
from passaudit.policy import automaton, bruteforce
from passaudit.policy.counting import count_ie_length, count_ie_naive, subset_sum_coefficients
from passaudit.policy.matrix import mat_mul, vec_times_power

ALPHA = "abAB12"


@st.composite
def small_policies(draw, with_extras: bool = True) -> Policy:
    n = draw(st.integers(2, 5))
    chars = draw(st.permutations(list(ALPHA)).map(lambda p: p[:n]))
    cuts = sorted(draw(st.sets(st.integers(1, n - 1), max_size=min(3, n - 1)))) if n > 1 else []
    bounds = [0, *cuts, n]
    parts = ["".join(chars[a:b]) for a, b in zip(bounds, bounds[1:])]
    classes = tuple(CharClass(f"c{i}", p, draw(st.booleans())) for i, p in enumerate(parts))
    lo = draw(st.integers(0, 3))
    hi = lo + draw(st.integers(0, 3))
    if not with_extras:
        return Policy(classes, lo, hi)
    pats = tuple(draw(st.lists(st.text(alphabet=ALPHA, min_size=1, max_size=3), max_size=2)))
    return Policy(
        classes, lo, hi,
        max_run=draw(st.sampled_from([None, 1, 2, 3])),
        forbidden=pats,
        casefold=draw(st.booleans()),
    )


def small_enough(p: Policy) -> bool:
    return sum(p.size**l for l in range(p.min_length, p.max_length + 1)) <= 20_000


@given(small_policies())
def test_count_equals_bruteforce(p):
    assume(small_enough(p))
    assert count_policy(p).by_length == bruteforce.count_by_length(p)


@given(small_policies())
def test_dp_equals_matrix_power(p):
    dfa = compile_policy(p)
    dp = automaton.forward_counts(dfa, p.max_length)
    for l in range(p.min_length, p.max_length + 1):
        assert automaton.count_matpow(dfa, l) == dp[l]
    assert automaton.count_range_matpow(dfa, p.min_length, p.max_length) == sum(dp[p.min_length : p.max_length + 1])


@given(small_policies())
def test_basic_invariants(p):
    r = count_policy(p)
    assert r.total == sum(r.by_length.values())
    for l, n in r.by_length.items():
        assert 0 <= n <= p.size**l
    assert (r.entropy_bits is None) == (r.total == 0)


@given(small_policies(with_extras=False), st.data())
def test_more_required_classes_never_increases_count(p, data):
    """Đơn điệu: R ⊆ R' ⇒ N_{R'}(ℓ) ≤ N_R(ℓ)."""
    flags = [c.required for c in p.classes]
    free = [i for i, f in enumerate(flags) if not f]
    assume(free)
    j = data.draw(st.sampled_from(free))
    stricter = Policy(
        tuple(CharClass(c.name, c.chars, c.required or i == j) for i, c in enumerate(p.classes)), p.min_length, p.max_length
    )
    a, b = count_policy(p).by_length, count_policy(stricter).by_length
    assert all(b[l] <= a[l] for l in a)


@given(small_policies(), st.text(alphabet=ALPHA, min_size=1, max_size=3))
def test_extra_forbidden_pattern_never_increases_count(p, pat):
    q = Policy(p.classes, p.min_length, p.max_length, p.max_run, p.forbidden + (pat,), p.casefold)
    a, b = count_policy(p).by_length, count_policy(q).by_length
    assert all(b[l] <= a[l] for l in a)


@given(small_policies(), st.integers(0, 2**31))
def test_sampler_output_valid(p, seed):
    r = count_policy(p)
    assume(r.total > 0)
    s = UniformSampler(p, random.Random(seed))
    assert s.total == r.total
    for x in s.sample_many(15):
        assert p.is_valid(x)


@given(small_policies(with_extras=False))
def test_bonferroni_bounds(p):
    for r in reduction_report(p):
        assert r.lower_bound <= r.lost_fraction <= r.upper_bound


@given(st.lists(st.integers(1, 12), max_size=7), st.integers(0, 12), st.integers(0, 60))
def test_grouped_ie_equals_naive(sizes, extra, l):
    total = sum(sizes) + extra
    assert count_ie_length(total, sizes, l) == count_ie_naive(total, sizes, l)
    coef = subset_sum_coefficients(sizes)
    assert sum(coef.values()) == (0 if sizes else 1)


@given(st.integers(0, 40), st.integers(0, 40), st.lists(st.lists(st.integers(0, 5), min_size=3, max_size=3), min_size=3, max_size=3))
def test_vec_power_is_homomorphism(a, b, m):
    v = [1, 2, 3]
    assert vec_times_power(v, m, a + b) == vec_times_power(vec_times_power(v, m, a), m, b)
    p2 = mat_mul(m, m)
    assert vec_times_power(v, p2, a) == vec_times_power(v, m, 2 * a)
