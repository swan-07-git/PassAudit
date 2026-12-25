"""Biên và giá trị chính xác của bộ lọc Bloom (bổ sung sau kiểm thử đột biến: bịt các mutant còn sống)."""

from __future__ import annotations

import math
import struct

import pytest

from passaudit.bloom import theory as T
from passaudit.bloom.filter import HEADER_SIZE, MAX_K, BloomFilter, BloomFormatError

H = struct.Struct("<4sBBHQQII")


def blob(magic=b"PABF", ver=1, k=3, r1=0, m=16, n=5, hid=1, r2=0, body=None) -> bytes:
    return H.pack(magic, ver, k, r1, m, n, hid, r2) + (bytes((m + 7) // 8) if body is None else body)


def test_header_is_32_bytes_and_valid_blob_loads_fields():
    assert HEADER_SIZE == 32 == H.size
    b = BloomFilter.from_bytes(blob(body=b"\x01\x80"))
    assert (b.m, b.k, b.n, bytes(b.bits)) == (16, 3, 5, b"\x01\x80")


@pytest.mark.parametrize(
    "data,msg",
    [
        (b"PABF", "quá ngắn"),
        (blob()[:31], "quá ngắn"),
        (blob(magic=b"XXXX"), "sai magic"),
        (blob(ver=2), "không được hỗ trợ"),
        (blob(hid=2), "không được hỗ trợ"),
        (blob(r1=1), "dự trữ"),
        (blob(r2=1), "dự trữ"),
        (blob(k=0), "ngoài miền"),
        (blob(k=MAX_K + 1), "ngoài miền"),
        (blob(m=0, body=b""), "ngoài miền"),
        (blob(m=2**32, body=b""), "ngoài miền"),
        (blob(body=b"\x00"), "không khớp"),
        (blob(body=b"\x00\x00\x00"), "không khớp"),
    ],
)
def test_each_corruption_is_rejected_with_its_own_message(data, msg):
    with pytest.raises(BloomFormatError, match=msg):
        BloomFilter.from_bytes(data)


def test_parameter_boundaries():
    assert BloomFilter.from_bytes(blob(k=MAX_K)).k == MAX_K
    assert BloomFilter(1, 1).m == 1 and BloomFilter(8, MAX_K).k == MAX_K
    for m, k in ((0, 1), (2**32, 1), (8, 0), (8, MAX_K + 1)):
        with pytest.raises(ValueError):
            BloomFilter(m, k)
    assert len(BloomFilter(9, 1).bits) == 2 and len(BloomFilter(8, 1).bits) == 1
    with pytest.raises(BloomFormatError):
        BloomFilter(16, 1, bits=bytearray(1))


def test_popcount_fill_and_membership_types():
    b = BloomFilter(16, 1, bits=bytearray(b"\x07\x80"))
    assert b.popcount() == 4 and b.fill_ratio() == 0.25
    f = BloomFilter(1 << 12, 4)
    f.add("mật khẩu")
    assert f.n == 1 and "mật khẩu" in f and "mật khẩu".encode() in f
    assert 12345 not in f and None not in f
    assert f.popcount() == len(set(f.positions("mật khẩu".encode())))
    assert f.positions(b"abc") == [(f.positions(b"abc")[0] + i * ((f.positions(b"abc")[1] - f.positions(b"abc")[0]) % f.m)) % f.m for i in range(4)]


def test_exact_values_of_theory():
    assert T.zero_bit_prob(2, 1, 1) == pytest.approx(0.5)
    assert T.zero_bit_prob(4, 2, 3) == pytest.approx(0.75**6)
    assert T.theoretical_fpr(10, 2, 5) == pytest.approx((1 - math.exp(-1.0)) ** 2)
    assert T.fpr_from_fill(0.5, 3) == 0.125
    # m = 2, k = 1: sau 1 khoá có 1 bit đặt ⇒ 1/2; sau 2 khoá: P(1 bit) = P(2 bit) = 1/2 ⇒ 3/4
    assert T.exact_fpr_ideal(2, 1, 1) == pytest.approx(0.5)
    assert T.exact_fpr_ideal(2, 1, 2) == pytest.approx(0.75)
    assert T.exact_fpr_ideal(2, 2, 1) == pytest.approx(0.5 * 0.25 + 0.5 * 1.0)
    assert T.optimal_k(1000, 100) == 7 and T.optimal_k(10, 100) == 1
    assert T.optimal_k(16000, 1000) == 11
    assert T.min_fpr_bound(1000, 10000) == pytest.approx(0.6185**10, rel=2e-3)
    assert T.min_fpr_bound(1, 1) == pytest.approx(2 ** -math.log(2))


def test_wilson_interval_reference_values():
    lo, hi = T.wilson_interval(5, 10)
    assert (lo, hi) == (pytest.approx(0.236593, abs=1e-5), pytest.approx(0.763407, abs=1e-5))
    lo, hi = T.wilson_interval(0, 100)
    assert lo == pytest.approx(0.0, abs=1e-15) and hi == pytest.approx(0.036995, abs=1e-5)
    lo, hi = T.wilson_interval(100, 100)
    assert hi == 1.0 and lo == pytest.approx(0.963005, abs=1e-5)
    lo, hi = T.wilson_interval(2, 4, z=1.0)
    assert (lo, hi) == (pytest.approx(0.276393, abs=1e-5), pytest.approx(0.723607, abs=1e-5))
    for bad in (0, -1):
        with pytest.raises(ValueError):
            T.wilson_interval(0, bad)


def test_smallest_legal_file_and_k_one_accepted():
    b = BloomFilter.from_bytes(blob(k=1, m=1, body=b"\x01"))
    assert (b.k, b.m) == (1, 1) and b.popcount() == 1
    assert T.optimal_k(100, 1000) == 1
    assert T.wilson_interval(1, 1)[1] == 1.0 and T.wilson_interval(0, 1)[0] == 0.0
    assert T.exact_fpr_ideal(1, 1, 1) == pytest.approx(1.0)
    assert T.exact_fpr_ideal(3, 1, 2) == pytest.approx((1 / 3) * (1 / 3) + (2 / 3) * (2 / 3))
