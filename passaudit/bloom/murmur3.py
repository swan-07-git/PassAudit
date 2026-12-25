"""MurmurHash3 x86 32-bit (Austin Appleby, 2011, miền công cộng) — TỰ CÀI ĐẶT (R1).

Đây là hàm băm duy nhất của tệp Bloom (``hash_id = 1``, xem ``docs/INTERFACES.md`` §1); bản
TypeScript phải cho đúng cùng kết quả trên ``tests/fixtures/murmur3_vectors.json``.

Thuật toán (mọi phép nhân/cộng/dịch đều theo modulo 2^32):

    h ← seed
    với mỗi khối 4 byte (little-endian) k:
        k ← k·c1;  k ← rotl(k, 15);  k ← k·c2
        h ← h XOR k;  h ← rotl(h, 13);  h ← h·5 + 0xe6546b64
    phần đuôi (1–3 byte còn lại), đọc little-endian thành k:
        k ← k·c1;  k ← rotl(k, 15);  k ← k·c2;  h ← h XOR k
    h ← h XOR len;  rồi fmix32:
        h ^= h >> 16;  h ·= 0x85ebca6b;  h ^= h >> 13;  h ·= 0xc2b2ae35;  h ^= h >> 16

``mmh3`` (nếu có) chỉ được dùng trong test để đối chứng, không bao giờ dùng trong lõi.
"""

from __future__ import annotations

import struct

_MASK = 0xFFFFFFFF
_C1 = 0xCC9E2D51
_C2 = 0x1B873593
_N = 0xE6546B64
_F1 = 0x85EBCA6B
_F2 = 0xC2B2AE35

# Hai hạt giống cố định của tệp Bloom (hash_id = 1): h1 dùng seed 0, h2 dùng SEED2.
SEED1 = 0
SEED2 = 0x9747B28C


def murmur3_x86_32(key: bytes, seed: int = 0) -> int:
    """Giá trị băm 32 bit không dấu của ``key`` (các byte) với hạt giống ``seed`` (0 ≤ seed < 2^32)."""
    if not 0 <= seed <= _MASK:
        raise ValueError("seed phải là số nguyên không dấu 32 bit")
    h = seed
    n = len(key)
    nblocks = n >> 2
    if nblocks:
        # Từng khối 4 byte, đọc little-endian (không phụ thuộc kiểu máy).
        for (k,) in struct.iter_unpack("<I", memoryview(key)[: nblocks << 2]):
            k = (k * _C1) & _MASK
            k = ((k << 15) | (k >> 17)) & _MASK
            k = (k * _C2) & _MASK
            h ^= k
            h = ((h << 13) | (h >> 19)) & _MASK
            h = (h * 5 + _N) & _MASK
    tail = n & 3
    if tail:
        # Đuôi 1..3 byte: byte thấp nhất ở vị trí thấp nhất (little-endian), không xoay h.
        k = int.from_bytes(key[nblocks << 2 :], "little")
        k = (k * _C1) & _MASK
        k = ((k << 15) | (k >> 17)) & _MASK
        k = (k * _C2) & _MASK
        h ^= k
    h ^= n & _MASK
    h ^= h >> 16
    h = (h * _F1) & _MASK
    h ^= h >> 13
    h = (h * _F2) & _MASK
    h ^= h >> 16
    return h
