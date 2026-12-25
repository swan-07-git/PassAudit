"""Bộ lọc Bloom (F6, T4) — tự cài đặt, định dạng tệp byte-chính-xác theo docs/INTERFACES.md §1.

Khoá = các byte UTF-8 nguyên văn của mật khẩu. Với băm đôi Kirsch–Mitzenmacher (hash_id = 1):
    h1 = murmur3_x86_32(key, 0),  h2 = murmur3_x86_32(key, 0x9747b28c),  vị trí thứ i = (h1 + i·h2) mod m, i < k.
Tính bằng số nguyên chính xác; với m < 2^32 và k ≤ 32 mọi số trung gian < 2^53 nên JavaScript dùng được ``Number``.
"""

from __future__ import annotations

import hashlib
import struct
from pathlib import Path

from .murmur3 import SEED1, SEED2, murmur3_x86_32

MAGIC = b"PABF"
VERSION = 1
HASH_ID = 1
HEADER_SIZE = 32
MAX_K = 32
_HEADER = struct.Struct("<4sBBHQQII")  # magic, version, k, reserved, m, n, hash_id, reserved


class BloomFormatError(ValueError):
    """Tệp Bloom không hợp lệ (sai magic/phiên bản/kích thước)."""


class BloomFilter:
    """Mảng m bit và k vị trí băm cho mỗi khoá; ``n`` đếm số lần ``add`` (không bỏ trùng)."""

    __slots__ = ("m", "k", "n", "bits")

    def __init__(self, m: int, k: int, n: int = 0, bits: bytearray | None = None) -> None:
        if not 1 <= m < 2**32:
            raise ValueError("m phải thoả 1 ≤ m < 2^32")
        if not 1 <= k <= MAX_K:
            raise ValueError(f"k phải thoả 1 ≤ k ≤ {MAX_K}")
        size = (m + 7) // 8
        if bits is None:
            bits = bytearray(size)
        elif len(bits) != size:
            raise BloomFormatError("độ dài mảng bit không khớp với m")
        self.m, self.k, self.n, self.bits = m, k, n, bits

    @classmethod
    def create(cls, m: int, k: int) -> "BloomFilter":
        return cls(m, k)

    # ------------------------------------------------------------------ băm
    @staticmethod
    def key_of(password: str | bytes) -> bytes:
        return password if isinstance(password, bytes) else password.encode("utf-8")

    def positions(self, key: bytes) -> list[int]:
        h1 = murmur3_x86_32(key, SEED1)
        h2 = murmur3_x86_32(key, SEED2)
        m = self.m
        return [(h1 + i * h2) % m for i in range(self.k)]

    # ------------------------------------------------------------------ thao tác
    def add(self, password: str | bytes) -> None:
        bits = self.bits
        for p in self.positions(self.key_of(password)):
            bits[p >> 3] |= 1 << (p & 7)
        self.n += 1

    def __contains__(self, password: object) -> bool:
        if not isinstance(password, (str, bytes)):
            return False
        bits = self.bits
        return all(bits[p >> 3] >> (p & 7) & 1 for p in self.positions(self.key_of(password)))

    def popcount(self) -> int:
        return int.from_bytes(self.bits, "little").bit_count()

    def fill_ratio(self) -> float:
        return self.popcount() / self.m

    # ------------------------------------------------------------------ tệp
    def to_bytes(self) -> bytes:
        return _HEADER.pack(MAGIC, VERSION, self.k, 0, self.m, self.n, HASH_ID, 0) + bytes(self.bits)

    def save(self, path: str | Path) -> str:
        """Ghi tệp, trả về SHA-256 (hex)."""
        data = self.to_bytes()
        Path(path).write_bytes(data)
        return hashlib.sha256(data).hexdigest()

    @classmethod
    def from_bytes(cls, data: bytes) -> "BloomFilter":
        if len(data) < HEADER_SIZE:
            raise BloomFormatError("tệp quá ngắn")
        magic, version, k, res1, m, n, hash_id, res2 = _HEADER.unpack_from(data)
        if magic != MAGIC:
            raise BloomFormatError("sai magic (không phải tệp PABF)")
        if version != VERSION or hash_id != HASH_ID:
            raise BloomFormatError("phiên bản hoặc hàm băm không được hỗ trợ")
        if res1 or res2:
            raise BloomFormatError("trường dự trữ phải bằng 0")
        if not 1 <= k <= MAX_K or not 1 <= m < 2**32:
            raise BloomFormatError("tham số k/m ngoài miền")
        if len(data) != HEADER_SIZE + (m + 7) // 8:
            raise BloomFormatError("kích thước tệp không khớp với m")
        return cls(m, k, n, bytearray(data[HEADER_SIZE:]))

    @classmethod
    def load(cls, path: str | Path) -> "BloomFilter":
        return cls.from_bytes(Path(path).read_bytes())
