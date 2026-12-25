"""F1/T1/N1: đếm bằng bù trừ, đối chứng vét cạn và đếm độc lập bằng quy hoạch động trên mặt nạ."""

from __future__ import annotations

import math
import random
from itertools import combinations

import pytest

from passaudit.policy import CharClass, Policy, PolicyError, count_policy, entropy_bits, ie_explain, standard_classes
from passaudit.policy import bruteforce
from passaudit.policy.bruteforce import set_partitions
from passaudit.policy.counting import count_ie_length, count_ie_naive, subset_sum_coefficients


def dp_mask_count(sizes: list[int], total: int, req: list[int], length: int) -> int:
    """Thuật toán độc lập với bù trừ: DP theo mặt nạ các lớp đã xuất hiện."""
    m = len(sizes)
    dp = {0: 1}
    for _ in range(length):
        nxt: dict[int, int] = {}
        for mask, c in dp.items():
            for j, sz in enumerate(sizes):
                nxt[mask | (1 << j)] = nxt.get(mask | (1 << j), 0) + c * sz
        dp = nxt
    need = sum(1 << j for j in req)
    return sum(c for mask, c in dp.items() if mask & need == need)


def test_known_value_94_len8():
    sizes = [26, 26, 10, 32]
    n = count_ie_length(94, sizes, 8)
    assert n == dp_mask_count(sizes, 94, [0, 1, 2, 3], 8)
    assert n == 2_807_657_387_458_560  # mốc hồi quy (tính độc lập bằng DP mặt nạ)


@pytest.mark.parametrize("length", [0, 1, 3, 4, 8, 20])
def test_ie_matches_independent_dp(length):
    sizes = [5, 3, 1, 7]
    for r in range(len(sizes) + 1):
        for R in combinations(range(len(sizes)), r):
            assert count_ie_length(sum(sizes), [sizes[j] for j in R], length) == dp_mask_count(
                sizes, sum(sizes), list(R), length
            )


def test_grouped_equals_naive_random():
    rng = random.Random(7)
    for _ in range(200):
        sizes = [rng.randint(1, 9) for _ in range(rng.randint(0, 7))]
        total = sum(sizes) + rng.randint(0, 20)  # có thể có lớp không bắt buộc
        l = rng.randint(0, 40)
        assert count_ie_length(total, sizes, l) == count_ie_naive(total, sizes, l)


def test_subset_sum_coefficients_properties():
    assert subset_sum_coefficients([]) == {0: 1}
    # Σ_J (−1)^{|J|} = 0 khi có ít nhất một lớp
    assert sum(subset_sum_coefficients([3, 5, 7]).values()) == 0
    # các lớp cùng kích thước: hệ số gộp lại (1, −m, C(m,2), …) và tổng = 0
    assert subset_sum_coefficients([2, 2]) == {0: 1, 2: -2, 4: 1}


def test_edge_cases():
    sig = (CharClass("a", "ab"), CharClass("b", "cd"))
    assert count_policy(Policy(sig, 0, 0)).total == 0  # rỗng không đủ lớp
    assert count_policy(Policy(tuple(CharClass(c.name, c.chars, False) for c in sig), 0, 0)).total == 1
    one = Policy((CharClass("all", "abc"),), 1, 4)  # một lớp = Σ: không ràng buộc thêm
    assert count_policy(one).by_length == {l: 3**l for l in range(1, 5)}
    with pytest.raises(PolicyError):
        count_ie_length(5, [1], -1)


def test_total_entropy_and_by_length():
    p = Policy(standard_classes(), 8, 12)
    r = count_policy(p)
    assert r.total == sum(r.by_length.values()) and r.lengths == [8, 9, 10, 11, 12]
    assert r.entropy_bits == pytest.approx(math.log2(r.total))
    assert entropy_bits(1) == 0.0 and entropy_bits(0) is None
    with pytest.raises(ValueError):
        entropy_bits(-1)


def test_method_selection_errors():
    p = Policy(standard_classes(), 1, 3, max_run=2)
    with pytest.raises(PolicyError, match="max_run"):
        count_policy(p, method="ie")
    with pytest.raises(PolicyError):
        count_policy(p, method="nope")
    assert count_policy(p).method == "dfa"
    assert count_policy(Policy(standard_classes(), 1, 3)).method == "ie"
    # ép dùng DFA/ma trận trên chính sách thuần lớp vẫn cho cùng kết quả
    base = Policy(standard_classes(), 1, 6)
    ref = count_policy(base).by_length
    assert count_policy(base, method="dfa").by_length == ref
    assert count_policy(base, method="matpow").by_length == ref


def test_dfa_work_budget():
    from passaudit.policy import ComplexityError

    p = Policy(standard_classes(), 1, 128, max_run=2)
    with pytest.raises(ComplexityError):
        count_policy(p, max_work=10)


def test_ie_explain_sums_to_count():
    p = Policy(standard_classes(), 8, 8)
    e = ie_explain(p, 8)
    assert not e["grouped"] and len(e["terms"]) == 16
    assert e["result"] == count_policy(p).by_length[8]
    many = Policy(tuple(CharClass(f"c{i}", chr(97 + i)) for i in range(8)), 8, 8)  # 2^8 = 256 > 64
    e2 = ie_explain(many, 9)
    assert e2["grouped"] and e2["result"] == count_policy(Policy(many.classes, 9, 9)).total


# --------------------------------------------------------------------------- N1 vét cạn
def test_small_vs_bruteforce_with_policy_object():
    """Đường đầy đủ (Policy → count_policy) so với vét cạn qua Policy.is_valid."""
    rng = random.Random(11)
    for _ in range(60):
        n = rng.randint(1, 5)
        chars = "abcde"[:n]
        assign, m = rng.choice(list(set_partitions(n)))
        classes = [CharClass(f"c{c}", "".join(ch for ch, a in zip(chars, assign) if a == c), bool(rng.getrandbits(1))) for c in range(m)]
        lo = rng.randint(0, 3)
        p = Policy(tuple(classes), lo, lo + rng.randint(0, 3))
        assert count_policy(p).by_length == bruteforce.count_by_length(p)


@pytest.mark.slow
def test_N1_exhaustive_all_partitions_and_required_subsets():
    """N1: khớp vét cạn trên MỌI chính sách (độ dài + lớp bắt buộc) với |Σ| ≤ 6, ℓ ≤ 7.

    Với mỗi |Σ| = n ≤ 6, mỗi phân hoạch của Σ thành m lớp, mỗi tập lớp bắt buộc R ⊆ [m] và
    mỗi ℓ ∈ [0, 7]: so sánh công thức bù trừ với đếm vét cạn (liệt kê toàn bộ n^ℓ xâu).
    """
    checked = partitions = 0
    for n in range(1, 7):
        for assign, m in set_partitions(n):
            partitions += 1
            sizes = [assign.count(c) for c in range(m)]
            hists = bruteforce.class_presence_histograms(assign, m, 7)
            for l in range(8):
                assert sum(hists[l].values()) == n**l  # đã liệt kê đủ n^ℓ xâu
                for Rmask in range(1 << m):
                    R = [j for j in range(m) if Rmask >> j & 1]
                    brute = bruteforce.count_required_from_histogram(hists[l], Rmask)
                    assert count_ie_length(n, [sizes[j] for j in R], l) == brute, (n, assign, R, l)
                    checked += 1
    # Phủ đầy đủ: số phân hoạch = B1+…+B6 (số Bell) = 1+2+5+15+52+203; mỗi phân hoạch k lớp cho 2^k tập R.
    assert partitions == 278
    assert checked == 8 * sum(2**m for n in range(1, 7) for _, m in set_partitions(n)) == 24_064


def test_enumerate_valid_and_cap():
    p = Policy((CharClass("a", "ab"), CharClass("b", "cd")), 2, 2)
    assert sorted(bruteforce.enumerate_valid(p)) == sorted(
        x + y for x in "abcd" for y in "abcd" if (x in "ab" and y in "cd") or (x in "cd" and y in "ab")
    )
    big = Policy(standard_classes(), 8, 8)
    from passaudit.policy import ComplexityError

    with pytest.raises(ComplexityError):
        bruteforce.count_by_length(big)
    with pytest.raises(ComplexityError):
        list(bruteforce.enumerate_valid(big))
    with pytest.raises(ValueError):
        bruteforce.class_presence_histograms([0, 5], 2, 2)


# ------------------------------------------------- kiểm thử đột biến (R3): khoảng trống đã bịt
# Mỗi test dưới đây bịt một nhóm "mutant còn sống" của lần chạy mutmut đầu tiên
# (xem reports/mutation_counting.md).
def _two_required_policy(**kw) -> Policy:
    return Policy(
        (CharClass("A", "abc", True), CharClass("B", "xy", True), CharClass("C", "9", False)),
        3,
        5,
        **kw,
    )


def test_ie_explain_exact_terms_ungrouped():
    """Từng số hạng (tập J, dấu, phần bị bỏ, cơ sở, giá trị) được kiểm bằng tay: |Σ| = 6."""
    e = ie_explain(_two_required_policy(), 3)
    assert e["length"] == 3 and e["alphabet_size"] == 6 and e["grouped"] is False
    assert e["unconstrained"] == 6**3
    assert e["terms"] == [
        {"subset": [], "sign": 1, "removed": 0, "base": 6, "value": 216},
        {"subset": ["A"], "sign": -1, "removed": 3, "base": 3, "value": -27},
        {"subset": ["B"], "sign": -1, "removed": 2, "base": 4, "value": -64},
        {"subset": ["A", "B"], "sign": 1, "removed": 5, "base": 1, "value": 1},
    ]
    assert e["result"] == 216 - 27 - 64 + 1 == 126


def test_ie_explain_exact_terms_grouped():
    """Nhánh nhóm theo tổng: 3 lớp bắt buộc cỡ 1,1,2 → c(0)=1, c(1)=-2, c(2)=0+(-1)+1... tính tay."""
    pol = Policy((CharClass("a", "a"), CharClass("b", "b"), CharClass("c", "cd")), 4, 4)
    # |Σ| = 4; tập con theo (kích thước bị bỏ): ∅→0 (+1); {a},{b}→1 (−1 mỗi tập); {c}→2 (−1);
    # {a,b}→2 (+1); {a,c},{b,c}→3 (+1 mỗi tập); {a,b,c}→4 (−1)  ⇒  c: 0:+1, 1:−2, 2:0 (bị bỏ), 3:+2, 4:−1
    e = ie_explain(pol, 4, max_subset_terms=4)  # 2^3 = 8 > 4 ⇒ phải nhóm
    assert e["grouped"] is True
    assert e["terms"] == [
        {"subset": None, "sign": 1, "removed": 0, "base": 4, "value": 256},
        {"subset": None, "sign": -2, "removed": 1, "base": 3, "value": -162},
        {"subset": None, "sign": 2, "removed": 3, "base": 1, "value": 2},
        {"subset": None, "sign": -1, "removed": 4, "base": 0, "value": 0},
    ]
    assert e["result"] == 256 - 162 + 2 - 0 == 96
    assert e["unconstrained"] == 4**4
    # đối chứng độc lập: 4 ký tự phân biệt, xâu dài 4 dùng đủ 3 lớp a, b, cd
    assert count_policy(pol).total == 96


def test_ie_explain_grouping_threshold_is_exact():
    """2^|R| == max_subset_terms ⇒ vẫn liệt kê từng tập; chỉ nhóm khi 2^|R| > max_subset_terms."""
    pol = _two_required_policy()  # |R| = 2 ⇒ 4 tập con
    assert ie_explain(pol, 3, max_subset_terms=4)["grouped"] is False
    assert ie_explain(pol, 3, max_subset_terms=3)["grouped"] is True
    six = Policy(tuple(CharClass(f"c{i}", chr(97 + i)) for i in range(6)), 6, 6)  # 2^6 = 64
    assert ie_explain(six, 6)["grouped"] is False  # ngưỡng mặc định 64
    seven = Policy(tuple(CharClass(f"c{i}", chr(97 + i)) for i in range(7)), 7, 7)  # 128 > 64
    assert ie_explain(seven, 7)["grouped"] is True


def test_dfa_result_reports_automaton_size():
    from passaudit.policy.automaton import compile_policy

    p = _two_required_policy(max_run=2)
    dfa = compile_policy(p)
    for method in ("dfa", "matpow"):
        r = count_policy(p, method=method)
        assert r.n_states == dfa.n_states > 0
        assert r.n_edges == dfa.n_edges > 0
    r_ie = count_policy(_two_required_policy())
    assert r_ie.method == "ie" and r_ie.n_states is None and r_ie.n_edges is None


def test_dfa_work_budget_boundary_and_message():
    from passaudit.policy import ComplexityError
    from passaudit.policy.automaton import compile_policy

    p = _two_required_policy(max_run=2)
    need = compile_policy(p).n_edges * (p.max_length + 1)
    assert count_policy(p, method="dfa", max_work=need).total > 0  # đúng ngân sách: vẫn chạy
    with pytest.raises(ComplexityError, match="ngân sách") as err:
        count_policy(p, method="dfa", max_work=need - 1)
    assert str(need - 1) in str(err.value)  # thông báo nêu đúng ngân sách đã đặt


def test_max_states_is_forwarded_to_compiler():
    from passaudit.policy import ComplexityError

    p = _two_required_policy(max_run=2)
    for method in ("dfa", "matpow"):
        with pytest.raises(ComplexityError, match="trạng thái"):
            count_policy(p, method=method, max_states=3)


def test_error_messages_are_informative():
    """Thông báo lỗi hiển thị cho người dùng (R6) nên được ghim nguyên văn."""
    import re

    from passaudit.policy.counting import count_ie_length

    def exact(msg: str) -> str:
        return "^" + re.escape(msg) + "$"

    with pytest.raises(ValueError, match=exact("số đếm không âm")):
        entropy_bits(-1)
    with pytest.raises(PolicyError, match=exact("Độ dài phải ≥ 0.")):
        count_ie_length(6, [3, 2], -1)
    with pytest.raises(PolicyError, match="Phương pháp đếm không hợp lệ: 'nope'"):
        count_policy(_two_required_policy(), method="nope")
    with pytest.raises(
        PolicyError,
        match=exact("Công thức bù trừ thuần chỉ áp dụng khi không có max_run/xâu cấm; dùng method='dfa'."),
    ):
        count_policy(_two_required_policy(max_run=2), method="ie")


def test_naive_ie_equals_grouped_ie_on_random_sizes():
    from passaudit.policy.counting import count_ie_length, count_ie_naive

    rng = random.Random(5)
    for _ in range(40):
        sizes = [rng.randint(1, 6) for _ in range(rng.randint(0, 5))]
        total = sum(sizes) + rng.randint(0, 4)
        for length in range(0, 6):
            assert count_ie_naive(total, sizes, length) == count_ie_length(total, sizes, length)
