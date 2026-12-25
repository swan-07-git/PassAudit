"""T4/F6: murmur3, Bloom (không âm tính giả, FPR, định dạng tệp), lý thuyết; bộ lọc thật 10^7 (nếu có)."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

from passaudit.bloom import (
    BloomFilter, BloomFormatError, choose, exact_fpr_ideal, murmur3_x86_32, optimal_k, theoretical_fpr,
    wilson_interval, zero_bit_prob,
)
from passaudit.bloom.filter import HEADER_SIZE

FX = Path(__file__).parent / "fixtures"
BLOOM = Path(__file__).resolve().parent.parent / "passaudit" / "web" / "data" / "bloom.bin"


def test_murmur3_published_vectors_and_fixture():
    assert murmur3_x86_32(b"", 0) == 0
    assert murmur3_x86_32(b"", 1) == 0x514E28B7
    assert murmur3_x86_32(b"hello", 0) == 0x248BFA47
    assert murmur3_x86_32(b"The quick brown fox jumps over the lazy dog", 0x9747B28C) == 0x2FA826CD
    for v in json.loads((FX / "murmur3_vectors.json").read_text()):
        assert murmur3_x86_32(bytes.fromhex(v["key_hex"]), v["seed"]) == v["hash"]


def test_murmur3_vs_mmh3_oracle():
    mmh3 = pytest.importorskip("mmh3")
    rng = random.Random(1)
    for _ in range(500):
        b = bytes(rng.randrange(256) for _ in range(rng.randint(0, 40)))
        s = rng.getrandbits(32)
        assert murmur3_x86_32(b, s) == mmh3.hash(b, s, signed=False)


@settings(max_examples=80, deadline=None, derandomize=True)
@given(st.lists(st.text(max_size=12), min_size=1, max_size=60, unique=True), st.integers(1, 9))
def test_no_false_negatives(words, k):
    bf = BloomFilter.create(2048, k)
    for w in words:
        bf.add(w)
    assert all(w in bf for w in words)


def test_save_load_roundtrip_and_header(tmp_path):
    bf = BloomFilter.create(1000, 5)
    for i in range(100):
        bf.add(f"pw{i}")
    data = bf.to_bytes()
    assert data[:4] == b"PABF" and data[4] == 1 and data[5] == 5 and len(data) == HEADER_SIZE + 125
    p = tmp_path / "x.bin"
    digest = bf.save(p)
    back = BloomFilter.load(p)
    assert (back.m, back.k, back.n, bytes(back.bits)) == (1000, 5, 100, bytes(bf.bits)) and len(digest) == 64
    assert back.to_bytes() == data


@pytest.mark.parametrize("mutate", [
    lambda d: b"XXXX" + d[4:], lambda d: d[:4] + b"\x02" + d[5:], lambda d: d[:-1], lambda d: d + b"\0", lambda d: d[:10],
    lambda d: d[:5] + b"\x00" + d[6:], lambda d: d[:6] + b"\x01" + d[7:],
])
def test_corrupt_files_rejected(mutate):
    data = BloomFilter.create(1000, 5).to_bytes()
    with pytest.raises(BloomFormatError):
        BloomFilter.from_bytes(mutate(data))


def test_tiny_fixture_matches():
    bf = BloomFilter.load(FX / "bloom_tiny.bin")
    cases = json.loads((FX / "bloom_cases.json").read_text())
    assert (bf.m, bf.k, bf.n) == (cases["m"], cases["k"], cases["n"])
    pos = neg = 0
    for q in cases["queries"]:
        assert (bytes.fromhex(q["key_hex"]) in bf) == q["present"]
        pos += q["present"]
        neg += not q["present"]
    assert pos >= 300 and neg >= 300


def test_fpr_on_small_filter_matches_theory_within_ci():
    """Trung bình trên nhiều bộ lọc độc lập: FPR đo nằm trong CI quanh giá trị chính xác dưới băm lý tưởng."""
    m, n, k, reps, q = 2048, 200, 7, 20, 10_000
    rng = random.Random(5)
    fps = 0
    for _ in range(reps):
        bf = BloomFilter.create(m, k)
        for _ in range(n):
            bf.add(rng.getrandbits(64).to_bytes(8, "little"))
        fps += sum((rng.getrandbits(64).to_bytes(8, "little") + b"?") in bf for _ in range(q))
    measured, ideal = fps / (reps * q), exact_fpr_ideal(m, k, n)
    # Băm đôi Kirsch–Mitzenmacher với m nhỏ cho FPR cao hơn băm lý tưởng vài phần trăm (khi h2 ≡ 0 mod m mọi vị trí
    # trùng nhau, và các vị trí không độc lập hoàn toàn): kiểm khớp trong dải hẹp, không đòi trùng khít.
    assert 0.95 <= measured / ideal <= 1.20
    assert abs(exact_fpr_ideal(m, k, n) - theoretical_fpr(m, k, n)) / theoretical_fpr(m, k, n) < 0.1


def test_theory_functions():
    assert zero_bit_prob(100, 3, 10) == pytest.approx((1 - 1 / 100) ** 30)
    assert optimal_k(160_000_000, 10_000_000) == 11
    assert abs(exact_fpr_ideal(64, 1, 10) - (1 - (1 - 1 / 64) ** 10)) < 1e-12  # k=1: FPR = E[X]/m
    # k = (m/n)·ln2 cực tiểu hoá FPR trong số các k nguyên
    best = min(range(1, 30), key=lambda k: theoretical_fpr(2048, k, 200))
    assert best == optimal_k(2048, 200)
    s = choose(10_000_000)
    assert s.file_bytes <= 20_000_000 and s.k == 11 and s.fpr < 5e-4
    lo, hi = wilson_interval(50, 1000)
    assert lo < 0.05 < hi and 0 <= lo and hi <= 1
    with pytest.raises(ValueError):
        wilson_interval(1, 0)


@pytest.mark.skipif(not BLOOM.exists(), reason="chưa dựng bloom.bin (python scripts/build_bloom.py)")
def test_shipped_bloom_file():
    bf = BloomFilter.load(BLOOM)
    assert BLOOM.stat().st_size <= 20_000_000 and bf.n == 10_000_000 and bf.k == 11
    for pw in ("123456", "password", "iloveyou", "qwerty", "12345678"):
        assert pw in bf
    rng = random.Random(3)
    fp = sum(("".join(rng.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(16))) in bf for _ in range(20_000))
    assert fp / 20_000 < 0.003  # kỳ vọng ≈ 0,00046 (xem reports/n3_bloom.md)
    assert abs(bf.fill_ratio() - (1 - zero_bit_prob(bf.m, bf.k, bf.n))) < 0.001
