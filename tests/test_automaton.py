"""T2: ô-tô-mát tích, đếm e₀ᵀAˡf bằng DP vectơ và lũy thừa nhanh ma trận; đối chứng vét cạn."""

from __future__ import annotations

import random

import pytest

from passaudit.policy import (
    CharClass,
    ComplexityError,
    Policy,
    compile_explicit,
    compile_policy,
    count_policy,
    standard_classes,
)
from passaudit.policy import automaton, bruteforce
from passaudit.policy.matrix import identity, mat_mul, mat_power, vec_mat, vec_times_power

ALPHA = "abAB12"


def random_policy(rng: random.Random) -> Policy:
    n = rng.randint(2, 5)
    chars = rng.sample(ALPHA, n)
    k = rng.randint(1, min(3, n))
    cuts = sorted(rng.sample(range(1, n), k - 1)) if k > 1 else []
    parts = [chars[a:b] for a, b in zip([0] + cuts, cuts + [n])]
    classes = tuple(CharClass(f"c{i}", "".join(p), bool(rng.getrandbits(1))) for i, p in enumerate(parts))
    pats = tuple(
        "".join(rng.choice(ALPHA) for _ in range(rng.randint(1, 3))) for _ in range(rng.randint(0, 2))
    )
    lo = rng.randint(0, 3)
    return Policy(
        classes,
        lo,
        lo + rng.randint(0, 3),
        max_run=rng.choice([None, 1, 2, 3]),
        forbidden=pats,
        casefold=bool(rng.getrandbits(1)),
    )


def test_dfa_matpow_explicit_all_match_bruteforce():
    rng = random.Random(2026)
    for _ in range(250):
        p = random_policy(rng)
        if sum(p.size**l for l in range(p.min_length, p.max_length + 1)) > 60_000:
            continue
        bf = bruteforce.count_by_length(p)
        assert count_policy(p, method="dfa").by_length == bf, p
        assert count_policy(p, method="matpow").by_length == bf, p
        ex = compile_explicit(p)
        assert {l: ex.count_matpow(l) for l in bf} == bf, p


def test_explicit_dfa_accepts_matches_is_valid():
    p = Policy((CharClass("a", "ab"), CharClass("b", "xy")), 0, 4, max_run=2, forbidden=("ay", "xx"))
    ex = compile_explicit(p)
    from itertools import product

    for l in range(5):
        for t in product(p.alphabet, repeat=l):
            s = "".join(t)
            assert ex.accepts(s) == p.is_valid(s), s
    assert ex.accepts("a" + "z") is False  # ký tự ngoài Σ → trạng thái chết


def test_range_matpow_is_sum_of_lengths():
    p = Policy((CharClass("a", "abc"), CharClass("b", "xy")), 0, 9, max_run=2, forbidden=("ab",))
    dfa = compile_policy(p)
    per = automaton.forward_counts(dfa, 9)
    assert automaton.count_range_matpow(dfa, 0, 9) == sum(per)
    assert automaton.count_range_matpow(dfa, 3, 7) == sum(per[3:8])
    assert automaton.count_range_matpow(dfa, 5, 5) == per[5]


def test_matpow_long_length_equals_dp():
    p = Policy(standard_classes(), 0, 0, max_run=2, forbidden=("ad", "da"))
    dfa = compile_policy(p)
    dp = automaton.forward_counts(dfa, 150)
    for l in (0, 1, 2, 17, 64, 150):
        assert automaton.count_matpow(dfa, l) == dp[l]


def test_unmerged_equals_merged():
    p = Policy(standard_classes(), 1, 30, max_run=2, forbidden=("pass",), casefold=True)
    dfa = compile_policy(p)
    assert automaton.forward_counts(dfa, 30, merged=False) == automaton.forward_counts(dfa, 30, merged=True)


def test_lumped_state_count_independent_of_alphabet_size():
    """Gộp nguyên tử: tăng kích thước các lớp không đổi số trạng thái (docs/proofs.md §2.3)."""
    small = Policy((CharClass("a", "ab"), CharClass("b", "xy")), 1, 5, max_run=2)
    big = Policy((CharClass("a", "abcdefgh"), CharClass("b", "xyzuvw")), 1, 5, max_run=2)
    assert compile_policy(small).n_states == compile_policy(big).n_states


def test_row_sums_count_allowed_characters():
    p = Policy(standard_classes(), 1, 4)
    dfa = compile_policy(p)
    a = dfa.dense_matrix()
    assert all(sum(row) == 94 for row in a)  # không ràng buộc chuyển ⇒ mọi ký tự đều hợp lệ
    q = Policy(standard_classes(), 1, 4, forbidden=("a",))
    assert all(sum(row) == 93 for row in compile_policy(q).dense_matrix())


def test_forbidden_chars_outside_sigma_are_ignored_and_empty_language():
    p = Policy((CharClass("a", "ab", False),), 0, 4, forbidden=("zz",))  # lớp không bắt buộc ⇒ N(0) = 1
    assert count_policy(p).by_length == {l: 2**l for l in range(5)}
    req = Policy((CharClass("a", "ab"),), 0, 4, forbidden=("zz",))  # bắt buộc ⇒ xâu rỗng bị loại
    assert count_policy(req).by_length == {0: 0, **{l: 2**l for l in range(1, 5)}}
    dead = Policy((CharClass("a", "a"),), 1, 3, forbidden=("a",))
    r = count_policy(dead)
    assert r.total == 0 and r.entropy_bits is None
    assert count_policy(dead, method="matpow").total == 0


def test_state_explosion_guard():
    p = Policy(tuple(CharClass(f"c{i}", chr(97 + i)) for i in range(10)), 1, 5, max_run=1)
    with pytest.raises(ComplexityError, match="trạng thái"):
        compile_policy(p, max_states=100)
    with pytest.raises(ComplexityError):
        compile_explicit(p, max_states=50)


def test_aho_corasick_overlap_and_nesting():
    # "aba" và "ba": xâu chứa "ba" luôn bị cấm kể cả khi "aba" chưa khớp trọn
    p = Policy((CharClass("a", "ab"),), 0, 6, forbidden=("aba", "ba"))
    assert count_policy(p).by_length == bruteforce.count_by_length(p)
    q = Policy((CharClass("a", "abc"),), 0, 6, forbidden=("abab", "bc", "cab"))
    assert count_policy(q).by_length == bruteforce.count_by_length(q)


# ------------------------------------------------------------------------------ ma trận
def test_matrix_helpers():
    a = [[1, 2], [3, 4]]
    assert mat_mul(a, identity(2)) == a
    assert mat_power(a, 0) == identity(2) and mat_power(a, 1) == a
    assert mat_power(a, 5) == mat_mul(mat_power(a, 2), mat_power(a, 3))
    assert vec_mat([1, 0], a) == [1, 2]
    assert vec_times_power([1, 0], a, 4) == mat_power(a, 4)[0]
    with pytest.raises(ValueError):
        vec_times_power([1, 0], a, -1)
    # Fibonacci: [[1,1],[1,0]]^n
    fib = vec_times_power([1, 0], [[1, 1], [1, 0]], 200)
    assert fib[1] == 280571172992510140037611932413038677189525
