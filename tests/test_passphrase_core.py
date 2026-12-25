"""F4/T3: cụm từ tiếng Việt — danh sách đúng 4096, entropy đúng, sinh đều (χ²), đối chứng âm."""

from __future__ import annotations

import json
import math
import random
import unicodedata
from pathlib import Path

import pytest

from passaudit.passphrase import (
    generate_passphrase, load_wordlist, min_entropy_bits_stripped, passphrase_entropy_bits, strip_marks,
)
from passaudit.policy.stats import chi_square_from_samples

FX = Path(__file__).parent / "fixtures"


def test_wordlist_properties():
    wl = load_wordlist()
    assert len(wl) == 4096 == len(set(wl))
    assert all(unicodedata.is_normalized("NFC", w) and w == w.lower() and " " not in w and 2 <= len(w) <= 7 for w in wl)
    fx = json.loads((FX / "passphrase_cases.json").read_text())
    assert list(wl[:5]) == fx["first"] and list(wl[-3:]) == fx["last"]
    assert all("-".join(wl[i] for i in c["indices"]) == c["phrase"] for c in fx["cases"])


def test_entropy_exact_and_stripped_is_lower():
    assert passphrase_entropy_bits(5) == 60.0
    assert passphrase_entropy_bits(4, add_digit=True) == pytest.approx(48 + math.log2(10) + math.log2(5))
    stripped = passphrase_entropy_bits(5, strip_diacritics=True)
    assert 40 < stripped < 60 and min_entropy_bits_stripped() < 7.7
    assert strip_marks("Đường Nguyễn") == "Duong Nguyen"


def test_generate_format_and_determinism():
    a = generate_passphrase(4, rng=random.Random(9), capitalize=True, add_digit=True)
    assert a == generate_passphrase(4, rng=random.Random(9), capitalize=True, add_digit=True)
    assert len(a.split("-")) == 5 and any(ch.isdigit() for ch in a)
    s = generate_passphrase(6, sep=" ", strip_diacritics=True)
    assert all(ord(c) < 128 or c.isalpha() for c in s) and strip_marks(s) == s
    with pytest.raises(ValueError):
        generate_passphrase(0)


def test_uniform_chi_square_and_negative_control():
    """Mỗi âm tiết đều trên 4096 ô (χ² với 4095 bậc tự do); bộ sinh chệch bị bác bỏ."""
    wl = load_wordlist()
    rng = random.Random(2026)
    good = [generate_passphrase(1, rng=rng) for _ in range(60_000)]
    assert chi_square_from_samples(wl, good).p_value > 0.01

    class Biased:
        def __init__(self) -> None:
            self.r = random.Random(1)

        def randrange(self, stop: int) -> int:
            return min(self.r.randrange(stop), self.r.randrange(stop))  # lệch về chỉ số nhỏ

    bad = [generate_passphrase(1, rng=Biased()) for _ in range(60_000)]
    assert chi_square_from_samples(wl, bad).p_value < 1e-6
