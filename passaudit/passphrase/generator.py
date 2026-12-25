"""Sinh cụm mật khẩu tiếng Việt (F4): chọn đều n âm tiết từ danh sách 4096 = 2^12 âm tiết.

Mỗi âm tiết được chọn độc lập và đều (``randbelow(4096)`` không chệch) ⇒ mỗi cụm n âm tiết có xác suất 4096^{-n}
và entropy đúng n·12 bit (chứng minh: docs/proofs_passphrase.md). Nếu thêm chữ số ngẫu nhiên 0..9 ở một vị trí
ngẫu nhiên: cộng log2(10) + log2(n+1) bit. Chế độ ``strip_diacritics`` bỏ dấu để gõ dễ hơn nhưng nhiều âm tiết
trùng dạng không dấu, nên entropy thực sự thấp hơn: tính bằng ``passphrase_entropy_bits(..., strip_diacritics=True)``
(entropy Shannon của phân phối kết quả, không phải n·12).
"""

from __future__ import annotations

import math
import secrets
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Protocol, cast

WORDLIST_PATH = Path(__file__).resolve().parent.parent / "web" / "data" / "vi_wordlist.txt"
WORDLIST_SIZE = 4096


class Rng(Protocol):
    def randrange(self, stop: int) -> int: ...


@lru_cache(maxsize=1)
def load_wordlist(path: Path = WORDLIST_PATH) -> tuple[str, ...]:
    words = tuple(w for w in path.read_text(encoding="utf-8").split("\n") if w)
    if len(words) != WORDLIST_SIZE or len(set(words)) != WORDLIST_SIZE:
        raise ValueError("danh sách từ phải có đúng 4096 âm tiết khác nhau")
    return words


def strip_marks(s: str) -> str:
    """Bỏ dấu thanh/mũ (đ→d)."""
    d = unicodedata.normalize("NFD", s).replace("đ", "d").replace("Đ", "D")
    return unicodedata.normalize("NFC", "".join(c for c in d if unicodedata.category(c) != "Mn"))


def generate_passphrase(
    n_words: int = 5,
    *,
    sep: str = "-",
    capitalize: bool = False,
    add_digit: bool = False,
    strip_diacritics: bool = False,
    rng: Rng | None = None,
    words: tuple[str, ...] | None = None,
) -> str:
    if not 1 <= n_words <= 32:
        raise ValueError("n_words phải trong 1..32")
    r: Rng = rng if rng is not None else cast(Rng, secrets.SystemRandom())
    wl = words if words is not None else load_wordlist()
    out = [wl[r.randrange(len(wl))] for _ in range(n_words)]
    if strip_diacritics:
        out = [strip_marks(w) for w in out]
    if capitalize:
        out = [w[:1].upper() + w[1:] for w in out]
    if add_digit:
        pos = r.randrange(n_words + 1)
        out.insert(pos, str(r.randrange(10)))
    return sep.join(out)


def passphrase_entropy_bits(n_words: int, *, add_digit: bool = False, strip_diacritics: bool = False,
                            words: tuple[str, ...] | None = None) -> float:
    """Entropy (bit) của phân phối đầu ra. Không dấu: Shannon của phân phối dạng không dấu của một âm tiết × n."""
    wl = words if words is not None else load_wordlist()
    if strip_diacritics:
        c = Counter(strip_marks(w) for w in wl)
        per = -sum((v / len(wl)) * math.log2(v / len(wl)) for v in c.values())
    else:
        per = math.log2(len(wl))
    total = n_words * per
    if add_digit:
        total += math.log2(10) + math.log2(n_words + 1)
    return total


def min_entropy_bits_stripped(words: tuple[str, ...] | None = None) -> float:
    """Min-entropy mỗi âm tiết ở chế độ không dấu: −log2(max xác suất một dạng không dấu)."""
    wl = words if words is not None else load_wordlist()
    c = Counter(strip_marks(w) for w in wl)
    return -math.log2(max(c.values()) / len(wl))
