"""T2 (Phương): Aho–Corasick công khai và Hopcroft; đối chứng ngây thơ / Moore / Myhill–Nerode."""

from __future__ import annotations

import itertools
import random

import pytest
from hypothesis import given, settings, strategies as st

from passaudit.automata import (
    AhoCorasick,
    canonical_form,
    count_by_length,
    equivalent,
    minimize,
    minimize_moore,
    minimize_policy,
)
from passaudit.policy import CharClass, Policy, count_policy
from passaudit.policy.automaton import ExplicitDFA, compile_explicit


# ------------------------------------------------------------------ Aho–Corasick
def naive_find(patterns: list[str], text: str, fold: bool = False) -> set[tuple[int, int, int]]:
    out = set()
    for idx, p in enumerate(patterns):
        if not p:
            continue
        pp, tt = (p.lower(), text.lower()) if fold else (p, text)
        i = tt.find(pp)
        while i != -1:
            out.add((i, i + len(p), idx))
            i = tt.find(pp, i + 1)
    return out


def test_ac_classic_example():
    ac = AhoCorasick(["he", "she", "his", "hers"])
    got = [(m.start, m.end_exclusive, m.pattern) for m in ac.find_all("ushers")]
    assert got == [(1, 4, "she"), (2, 4, "he"), (2, 6, "hers")]
    assert ac.contains_any("xxhisxx") and not ac.contains_any("xyz")


def test_ac_random_vs_naive():
    rng = random.Random(2026)
    for _ in range(400):
        alpha = "abc" if rng.random() < 0.7 else "aấb"
        pats = ["".join(rng.choice(alpha) for _ in range(rng.randint(0, 4))) for _ in range(rng.randint(0, 6))]
        text = "".join(rng.choice(alpha) for _ in range(rng.randint(0, 25)))
        ac = AhoCorasick(pats)
        got = {(m.start, m.end_exclusive, m.index) for m in ac.find_all(text)}
        assert got == naive_find(pats, text)
        assert ac.contains_any(text) == bool(got)


def test_ac_casefold_and_unicode():
    ac = AhoCorasick(["Mật", "KHẨU"], casefold=True)
    ms = ac.find_all("Mật khẩu: mẬt")
    assert [(m.start, m.end_exclusive, m.pattern) for m in ms] == [(0, 3, "Mật"), (4, 8, "KHẨU"), (10, 13, "Mật")]
    assert len(AhoCorasick(["ab", "ab"]).find_all("ab")) == 2  # mẫu trùng: hai chỉ số
    assert AhoCorasick(["", "a"]).empty_indices == (0,)


def test_ac_step_and_dfa_language():
    ac = AhoCorasick(["aba", "ba"])
    dfa = ac.to_dfa("ab", language="avoids")
    for n in range(0, 9):
        for w in map("".join, itertools.product("ab", repeat=n)):
            assert dfa.accepts(w) == ("aba" not in w and "ba" not in w)
    st_ = 0
    for ch in "ab":
        st_ = ac.step(st_, ch)
    assert not ac.is_bad(st_)  # "ab" chỉ là tiền tố của "aba"
    assert ac.is_bad(ac.step(st_, "a"))  # đọc thêm 'a' ⇒ "aba" khớp
    assert ac.is_bad(ac.step(ac.step(0, "b"), "a"))  # "ba" khớp


# ------------------------------------------------------------------ Hopcroft
def random_dfa(rng: random.Random, n: int, alphabet: str = "ab", p_missing: float = 0.2) -> ExplicitDFA:
    delta = [{c: rng.randrange(n) for c in alphabet if rng.random() > p_missing} for _ in range(n)]
    return ExplicitDFA(alphabet, delta, [rng.random() < 0.4 for _ in range(n)], 0)


def language(d: ExplicitDFA, max_len: int) -> list[str]:
    return [
        w for n in range(max_len + 1) for w in map("".join, itertools.product(d.alphabet, repeat=n)) if d.accepts(w)
    ]


def nerode_classes(d: ExplicitDFA) -> int:
    """Số lớp Nerode *khác chết* của các trạng thái với tới được, tính độc lập bằng xâu phân biệt."""
    reach = {d.start}
    frontier = [d.start]
    while frontier:
        p = frontier.pop()
        for q in d.delta[p].values():
            if q not in reach:
                reach.add(q)
                frontier.append(q)
    n = len(reach) + 1
    words = [w for k in range(n + 1) for w in map("".join, itertools.product(d.alphabet, repeat=k))]

    def acc(q: int | None, w: str) -> bool:
        for ch in w:
            q = None if q is None else d.delta[q].get(ch)
        return q is not None and d.accepting[q]

    sigs = {tuple(acc(q, w) for w in words) for q in reach}
    return len([s for s in sigs if any(s)])  # bỏ lớp "chết" (không chấp nhận xâu nào)


def test_hopcroft_random_language_nerode_and_moore():
    rng = random.Random(7)
    for _ in range(250):
        d = random_dfa(rng, rng.randint(1, 7), rng.choice(["ab", "abc"]))
        h, m = minimize(d), minimize_moore(d)
        assert language(h, 6) == language(d, 6)
        assert h.n_states == nerode_classes(d) or (h.n_states == 1 and nerode_classes(d) == 0)
        assert (h.delta, h.accepting) == (m.delta, m.accepting)  # cùng dạng chuẩn tắc
        assert minimize(h).delta == h.delta  # luỹ đẳng
        assert equivalent(d, h)


def test_hopcroft_edge_cases():
    empty = ExplicitDFA("ab", [{"a": 1}, {}], [False, False], 0)
    assert minimize(empty).n_states == 1 and not minimize(empty).accepting[0]
    sigma_star = ExplicitDFA("ab", [{"a": 0, "b": 1}, {"a": 0, "b": 1}], [True, True], 0)
    m = minimize(sigma_star)
    assert m.n_states == 1 and m.accepting == [True] and m.delta == [{"a": 0, "b": 0}]
    assert not equivalent(empty, sigma_star)
    assert minimize(ExplicitDFA("", [{}], [True], 0)).accepting == [True]


def test_negative_control_wrong_minimizer_is_caught():
    """Bộ 'tối thiểu hoá' cố ý sai (gộp mọi trạng thái cùng nhãn nhận) phải bị test ngôn ngữ bắt được."""
    d = ExplicitDFA("ab", [{"a": 1, "b": 0}, {"a": 1, "b": 0}], [False, True], 0)  # kết thúc bằng 'a'
    wrong = ExplicitDFA("ab", [{"a": 0, "b": 0}], [False], 0)
    assert language(wrong, 4) != language(d, 4)
    assert not equivalent(d, wrong)


def random_policy(rng: random.Random) -> Policy:
    n = rng.randint(2, 5)
    chars = rng.sample("abAB12", n)
    k = rng.randint(1, min(3, n))
    cuts = sorted(rng.sample(range(1, n), k - 1)) if k > 1 else []
    parts = [chars[a:b] for a, b in zip([0] + cuts, cuts + [n])]
    classes = tuple(CharClass(f"c{i}", "".join(p), bool(rng.getrandbits(1))) for i, p in enumerate(parts))
    pats = tuple("".join(rng.choice("abAB12") for _ in range(rng.randint(1, 3))) for _ in range(rng.randint(0, 2)))
    lo = rng.randint(0, 3)
    return Policy(classes, lo, lo + rng.randint(0, 3), max_run=rng.choice([None, 1, 2, 3]), forbidden=pats,
                  casefold=bool(rng.getrandbits(1)))


def test_minimized_policy_counts_match_count_policy():
    rng = random.Random(99)
    shrunk = same = 0
    for _ in range(120):
        p = random_policy(rng)
        full = compile_explicit(p)
        mini = minimize_policy(p)
        assert mini.n_states <= full.n_states
        shrunk += mini.n_states < full.n_states
        same += mini.n_states == full.n_states
        cnt = count_by_length(mini, p.max_length)
        assert {l: cnt[l] for l in range(p.min_length, p.max_length + 1)} == count_policy(p).by_length
    assert shrunk > 0  # có chính sách thật sự rút gọn được


@settings(max_examples=60, deadline=None)
@given(st.lists(st.text("ab", min_size=1, max_size=3), min_size=1, max_size=3), st.integers(0, 6))
def test_property_forbidden_substrings(pats, n):
    ac = AhoCorasick(pats)
    dfa = minimize(ac.to_dfa("ab", language="avoids"))
    expect = sum(1 for w in map("".join, itertools.product("ab", repeat=n)) if not any(p in w for p in pats))
    assert count_by_length(dfa, n)[n] == expect
    assert canonical_form(dfa).delta == dfa.delta


def test_hopcroft_scales_on_large_input():
    """Một DFA 'đếm modulo' lớn: số trạng thái giữ nguyên n (đã tối thiểu) — kiểm tra không bùng nổ chi phí."""
    n = 600
    d = ExplicitDFA("ab", [{"a": (i + 1) % n, "b": i} for i in range(n)], [i == 0 for i in range(n)], 0)
    assert minimize(d).n_states == n
    redundant = ExplicitDFA("ab", [{"a": (i + 1) % (2 * n), "b": i} for i in range(2 * n)],
                            [i % n == 0 for i in range(2 * n)], 0)
    assert minimize(redundant).n_states == n  # hai bản sao gộp về một
