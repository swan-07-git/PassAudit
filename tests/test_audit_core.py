"""Kiểm thử lõi audit F3 (bản tham chiếu Python): bộ dò, quy hoạch động tối ưu, tính tất định, độ bền."""

from __future__ import annotations

import json
import math
import random
import time
import unicodedata
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from passaudit.audit import analyze
from passaudit.audit import engine as E

FIXTURE = Path(__file__).parent / "fixtures" / "audit_cases.json"


def kinds(pw: str) -> set[str]:
    return {p.type for p in analyze(pw).sequence}


# ---------------------------------------------------------------- bộ dò
def test_dictionary_and_rank():
    r = analyze("password")
    assert r.score == 0 and "top100_password" in r.warnings
    assert [p.type for p in r.sequence] == ["dictionary"]
    assert dict(r.sequence[0].extra)["rank"] <= 5  # từ phổ biến nhất


def test_case_variants_cost_more_but_stay_weak():
    base, cap, mixed = (analyze(x).guesses_log10 for x in ("password", "Password", "PaSsWoRd"))
    assert base < cap < mixed
    # số đoán toàn phần = g + 1 (l = 1: l!·g + D^0), nên so sánh phần g sau khi trừ 1
    g_lower, g_upper = 10.0**base - 1.0, 10.0 ** analyze("PASSWORD").guesses_log10 - 1.0
    assert g_upper == pytest.approx(2.0 * g_lower, rel=1e-9)


def test_leet_detected_and_cheaper_than_bruteforce():
    r = analyze("p@ssw0rd")
    assert [p.type for p in r.sequence] == ["leet"] and r.score == 0
    assert r.guesses_log10 < 3
    assert analyze("p@ssw0rd").guesses_log10 > analyze("password").guesses_log10


def test_keyboard_walk_and_shift():
    assert kinds("qwertyuiop") <= {"keyboard", "dictionary"}
    r = analyze("1qaz2wsx")
    assert r.score <= 1 and "keyboard" in {p.type for p in r.patterns}
    # đi vòng quanh bàn phím không có chuỗi liên tiếp nào
    assert "keyboard" not in kinds("qpzm")


def test_dates_all_formats():
    for pw, fmt in (("25122026", "dmy"), ("24/12/2026", "dmy"), ("1990-05-17", "ymd"), ("170590", "dmy"), ("05171990", "mdy")):
        ds = [p for p in analyze(pw).patterns if p.type == "date"]
        assert any(dict(p.extra)["format"] == fmt for p in ds), (pw, ds)
    # ngày không tồn tại không bị coi là ngày
    assert not [p for p in analyze("31/02/2020").patterns if p.type == "date" and p.j - p.i + 1 == 10]
    assert analyze("25122026").score <= 2


def test_repeat_and_sequence():
    assert "repeat" in {p.type for p in analyze("abababab").patterns}
    assert "repeat" in {p.type for p in analyze("zzzz").patterns}
    seq = [p for p in analyze("987654").patterns if p.type == "sequence"]
    assert seq and dict(seq[0].extra)["step"] == -1
    assert analyze("abcdefgh").score == 0


def test_vietnamese_with_and_without_diacritics():
    for pw in ("matkhau", "đẹptrai"):
        assert analyze(pw).score <= 1, pw
    assert analyze("yêuem").score <= 2  # "em" chỉ 2 ký tự (< MIN_TOKEN) nên tính vét cạn
    assert analyze("xinchao").score <= 2  # hai âm tiết ghép: 2!·rank₁·rank₂ + 10⁴
    assert any(p.type == "dictionary" and dict(p.extra)["dictionary"] == "vietnamese" for p in analyze("matkhau").patterns)


def test_strong_random_is_bruteforce_and_scores_high():
    r = analyze("xK#9vLm2$qZ!")
    assert r.score == 4 and [p.type for p in r.sequence] == ["bruteforce"]
    assert r.cardinality == 26 + 26 + 10 + 33
    assert r.guesses_log10 == pytest.approx(12 * math.log10(r.cardinality), abs=1e-6)


def test_empty_and_edge_inputs():
    r = analyze("")
    assert (r.length, r.score, r.guesses_log10, r.sequence) == (0, 0, 0.0, [])
    for pw in (" ", "\t\n", "😀😀😀😀", "ПАРОЛЬ", "密码123456", "a" * 60):
        r = analyze(pw)
        assert 0 <= r.score <= 4


def test_nfc_normalization_makes_forms_equal():
    a, b = "Mật khẩu 2026", unicodedata.normalize("NFD", "Mật khẩu 2026")
    assert analyze(a).to_dict() == analyze(b).to_dict()


def test_warning_codes_and_crack_time_text():
    assert "digits_only" in analyze("123456").warnings and "short" in analyze("123456").warnings
    assert analyze("123456").crack_time["offline_1e10"] == "dưới 1 giây"
    assert E.crack_time_text(30.0, 1e4) == "hàng triệu năm trở lên"
    assert E.crack_time_text(5.0, 1e4) == "10 giây"
    assert E.crack_time_text(8.0, 1e4).endswith("giờ")


# ---------------------------------------------------------------- quy hoạch động tối ưu (so với vét cạn)
def exhaustive(n: int, cands: list[E.Pattern], card: int, use_fact: bool = True) -> float:
    bf = math.log10(card)
    by_start: dict[int, list[E.Pattern]] = {}
    for p in cands:
        by_start.setdefault(p.i, []).append(p)
    best = [math.inf]

    def rec(pos: int, l: int, acc: float) -> None:
        if l > E.LMAX:
            return
        if pos == n:
            tot = E.log10_add((E.log10_factorial(l) if use_fact else 0.0) + acc, E.PENALTY_LOG10 * (l - 1))
            best[0] = min(best[0], tot)
            return
        for p in by_start.get(pos, []):
            rec(p.j + 1, l + 1, acc + p.log10_guesses)
        for m in range(1, n - pos + 1):
            rec(pos + m, l + 1, acc + m * bf)

    rec(0, 0, 0.0)
    return best[0]


def test_best_cover_matches_exhaustive_search():
    rng = random.Random(7)
    for _ in range(300):
        n = rng.randint(1, 7)
        cands = []
        for _ in range(rng.randint(0, 6)):
            i = rng.randrange(n)
            j = rng.randrange(i, n)
            cands.append(E.Pattern("dictionary", i, j, "x" * (j - i + 1), rng.uniform(0.0, 4.0)))
        card = rng.choice([10, 26, 36, 62, 94])
        total, seq = E.best_cover(n, cands, card)
        assert total == pytest.approx(exhaustive(n, cands, card), abs=1e-9)
        # đường phủ trả về là một phân hoạch liên tục [0,n) và đúng bằng giá trị đã báo
        pos = 0
        acc = 0.0
        for p in seq:
            assert p.i == pos
            pos = p.j + 1
            acc += p.log10_guesses
        assert pos == n
        l = len(seq)
        recomputed = E.log10_add(E.log10_factorial(l) + acc, E.PENALTY_LOG10 * (l - 1))
        assert recomputed == pytest.approx(total, abs=1e-9)


def test_best_cover_negative_control_wrong_cost_model_is_detected():
    """Vét cạn với mô hình chi phí sai (bỏ giai thừa) phải lệch DP ở ít nhất một ca → test vét cạn thực sự có sức bắt lỗi."""
    rng = random.Random(7)
    diffs = 0
    for _ in range(200):
        n = rng.randint(3, 7)
        cands = [E.Pattern("dictionary", i, i + 1, "xx", rng.uniform(0.0, 1.0)) for i in range(n - 1)]
        total, _seq = E.best_cover(n, cands, 26)
        if abs(total - exhaustive(n, cands, 26, use_fact=False)) > 1e-6:
            diffs += 1
    assert diffs > 20


# ---------------------------------------------------------------- tất định + fixture + độ bền
def test_fixture_cases_reproduced_exactly():
    cases = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert len(cases) >= 300
    for c in cases:
        r = analyze(c["password"])
        assert r.score == c["score"], c["password"]
        assert round(r.guesses_log10, 3) == c["guesses_log10"], c["password"]
        assert [[p.type, p.i, p.j] for p in r.sequence] == c["sequence"], c["password"]
        assert r.warnings == c["warnings"], c["password"]


@settings(max_examples=300, deadline=None, derandomize=True, suppress_health_check=[HealthCheck.too_slow])
@given(st.text(max_size=60))
def test_any_unicode_text_is_safe_and_partitioned(pw: str):
    r = analyze(pw)
    n = len(unicodedata.normalize("NFC", pw))
    assert r.length == n and 0 <= r.score <= 4
    pos = 0
    for p in r.sequence:
        assert p.i == pos and p.j >= p.i
        pos = p.j + 1
    assert pos == n
    if n:
        assert r.guesses_log10 > 0 and math.isfinite(r.guesses_log10)


def test_long_password_is_fast_and_extra_chars_do_not_weaken_bruteforce():
    rng = random.Random(3)
    pw = "".join(rng.choice("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%") for _ in range(200))
    t = time.perf_counter()
    r = analyze(pw)
    assert time.perf_counter() - t < 1.0
    assert r.score == 4 and r.guesses_log10 > 300


def test_permutation_of_patterns_never_helps_attacker_monotonic_in_appending_random():
    """Nối thêm 8 ký tự ngẫu nhiên vào mật khẩu yếu luôn làm tăng số đoán."""
    rng = random.Random(11)
    for w in ("password", "qwerty", "25122026", "matkhau"):
        base = analyze(w).guesses_log10
        for _ in range(5):
            tail = "".join(rng.choice("xqzjkvw#%^&*") for _ in range(8))
            assert analyze(w + tail).guesses_log10 > base


def test_data_dictionaries_loaded():
    d = E.default_data()
    assert [x.name for x in d.dictionaries] == ["passwords", "english", "vietnamese"]
    assert len(d.dictionaries[0].rank) >= 9000
    assert "123456" in d.dictionaries[0].rank and d.dictionaries[0].rank["password"] <= 10
