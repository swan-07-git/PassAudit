"""Mô hình Markov bậc n theo ký tự với nội suy Witten–Bell (F5), chuẩn hoá đúng theo cấu trúc.

Đặc tả (M1). Bảng chữ cái Σ (mặc định 95 ký tự ASCII in được) cộng ký hiệu kết thúc ``$`` (chỉ số ``A−1``); dùng
*cùng một chỉ số* ``END`` làm ký hiệu đệm đầu chuỗi ``^`` trong ngữ cảnh. Với mật khẩu x = c_1…c_L, đặt c_{L+1} = END,
c_{1−d} = END (đệm): xác suất của x là  p(x) = Π_{t=1}^{L+1} P(c_t | c_{t−n} … c_{t−1}).

Phân phối điều kiện theo nội suy Witten–Bell: P_{−1} = đều 1/A; với j = 0..n và ngữ cảnh h_j gồm j ký tự cuối,
    P_j(c) = ( C_j(h_j, c) + T_j(h_j) · P_{j−1}(c) ) / ( C_j(h_j) + T_j(h_j) ),
C_j(h) = Σ_c C_j(h, c), T_j(h) = #{c : C_j(h, c) > 0}; nếu C_j(h) = 0 thì P_j = P_{j−1}.
Tổng_c P_j(c) = (C + T·1)/(C + T) = 1 bằng quy nạp ⇒ chuẩn hoá đúng với mọi dữ liệu huấn luyện.
Mọi ký tự (kể cả END) có xác suất > 0 nhờ lớp nền đều ⇒ p(x) > 0 với mọi xâu hữu hạn.
"""

from __future__ import annotations

import bisect
import math
import random
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

import numpy as np

PRINTABLE = "".join(chr(c) for c in range(0x20, 0x7F))
UNKNOWN_COST = 16 * 256  # chi phí cố định (1/256 bit) của một ký tự ngoài bảng chữ cái khi chấm bằng cost nguyên


class MarkovModel:
    """Mô hình bậc ``order`` đã huấn luyện (bảng đếm dày đặc theo từng bậc j = 0..order)."""

    def __init__(self, order: int, alphabet: str = PRINTABLE) -> None:
        if not 0 <= order <= 4:
            raise ValueError("order phải trong 0..4")
        if len(set(alphabet)) != len(alphabet) or not alphabet:
            raise ValueError("bảng chữ cái phải gồm các ký tự khác nhau")
        self.order = order
        self.alphabet = alphabet
        self.A = len(alphabet) + 1
        self.END = len(alphabet)
        self.index = {c: i for i, c in enumerate(alphabet)}
        self.counts: list[np.ndarray] = [np.zeros((self.A**j, self.A), dtype=np.uint32) for j in range(order + 1)]
        self.tot: list[np.ndarray] = []
        self.types: list[np.ndarray] = []
        self._row_cache: dict[tuple[int, ...], np.ndarray] = {}
        self._cum_cache: dict[tuple[int, ...], np.ndarray] = {}
        self.n_train = 0

    # ------------------------------------------------------------------ huấn luyện
    def encode(self, text: str) -> list[int] | None:
        """Chỉ số các ký tự, hoặc None nếu có ký tự ngoài bảng chữ cái."""
        try:
            return [self.index[c] for c in text]
        except KeyError:
            return None

    def _ctx_id(self, hist: tuple[int, ...], j: int) -> int:
        ctx = 0
        a = 1
        for d in range(1, j + 1):
            ctx += hist[-d] * a
            a *= self.A
        return ctx

    def fit(self, passwords: Iterable[str]) -> "MarkovModel":
        """Huấn luyện bằng Python thuần (dành cho dữ liệu nhỏ/kiểm thử). Mật khẩu có ký tự lạ bị bỏ."""
        pad = (self.END,) * self.order
        for pw in passwords:
            enc = self.encode(pw)
            if enc is None:
                continue
            seq = pad + tuple(enc) + (self.END,)
            for t in range(self.order, len(seq)):
                for j in range(self.order + 1):
                    self.counts[j][self._ctx_id(seq[:t], j), seq[t]] += 1
            self.n_train += 1
        self.finalize()
        return self

    def finalize(self) -> None:
        self.tot = [c.sum(axis=1, dtype=np.uint64).astype(np.uint64) for c in self.counts]
        self.types = [np.count_nonzero(c, axis=1).astype(np.uint32) for c in self.counts]
        self._row_cache.clear()
        self._cum_cache.clear()

    def truncate(self, order: int) -> "MarkovModel":
        """Mô hình bậc thấp hơn dùng chung các bảng đếm bậc 0..order (không sao chép dữ liệu)."""
        if not 0 <= order <= self.order:
            raise ValueError("order không hợp lệ")
        m = MarkovModel(order, self.alphabet)
        m.counts = self.counts[: order + 1]
        m.n_train = self.n_train
        m.tot, m.types = self.tot[: order + 1], self.types[: order + 1]
        return m

    # ------------------------------------------------------------------ xác suất
    def row(self, hist: tuple[int, ...]) -> np.ndarray:
        """P(· | lịch sử) là vectơ độ dài A (``hist`` = các chỉ số ký tự trước đó; tự đệm END ở bên trái)."""
        n = self.order
        if len(hist) < n:
            hist = (self.END,) * (n - len(hist)) + hist
        else:
            hist = hist[len(hist) - n :] if n else ()
        r = self._row_cache.get(hist)
        if r is not None:
            return r
        p = np.full(self.A, 1.0 / self.A)
        for j in range(n + 1):
            ctx = self._ctx_id(hist, j)
            c = int(self.tot[j][ctx])
            if c:
                t = int(self.types[j][ctx])
                p = (self.counts[j][ctx] + t * p) / (c + t)
        if len(self._row_cache) > 150_000:
            self._row_cache.clear()
        self._row_cache[hist] = p
        return p

    def log2_prob(self, text: str) -> float:
        enc = self.encode(text)
        if enc is None:
            return float("-inf")
        hist: tuple[int, ...] = ()
        total = 0.0
        for c in (*enc, self.END):
            total += math.log2(self.row(hist)[c])
            hist = (*hist, c)[-self.order :] if self.order else ()
        return total

    def cost_matrix(self) -> np.ndarray:
        """Chi phí nguyên c = round(−log2 P · 256) cho mọi (ngữ cảnh bậc n, ký tự): shape (A^n, A), uint16."""
        n, A = self.order, self.A
        out = np.zeros((A**n, A), dtype=np.uint16)
        for ctx in range(A**n):
            hist = tuple((ctx // A ** (d - 1)) % A for d in range(n, 0, -1))  # giải mã ctx_id: ký tự gần nhất ở chữ số thấp nhất
            out[ctx] = np.minimum(np.rint(-np.log2(self.row(hist)) * 256), 65535).astype(np.uint16)
        return out

    def cost_int(self, text: str, matrix: np.ndarray | None = None) -> int:
        """Tổng chi phí nguyên của mật khẩu (đúng cái bản TypeScript tính). Ký tự lạ: UNKNOWN_COST và đặt lại ngữ cảnh."""
        mat = matrix if matrix is not None else self.cost_matrix()
        hist: tuple[int, ...] = ()
        total = 0
        for ch in text:
            c = self.index.get(ch)
            if c is None:
                total += UNKNOWN_COST
                hist = ()
                continue
            total += int(mat[self._ctx_id((self.END,) * self.order + hist, self.order), c])
            hist = (*hist, c)[-self.order :] if self.order else ()
        total += int(mat[self._ctx_id((self.END,) * self.order + hist, self.order), self.END])
        return total

    # ------------------------------------------------------------------ lấy mẫu
    def _cum(self, hist: tuple[int, ...]) -> np.ndarray:
        c = self._cum_cache.get(hist)
        if c is None:
            c = np.cumsum(self.row(hist))
            c[-1] = 1.0
            if len(self._cum_cache) > 150_000:
                self._cum_cache.clear()
            self._cum_cache[hist] = c
        return c

    def sample(self, rng: random.Random, max_len: int = 64) -> tuple[str | None, float]:
        """Lấy một xâu Y ~ p. Trả (xâu, log2 p(Y)); nếu |Y| > max_len trả (None, log2 p của phần đã sinh)."""
        hist: tuple[int, ...] = (self.END,) * self.order
        out: list[str] = []
        lp = 0.0
        for _ in range(max_len + 1):
            cum = self._cum(hist)
            c = int(np.searchsorted(cum, rng.random(), side="right"))
            c = min(c, self.A - 1)
            lp += math.log2(self.row(hist)[c])
            if c == self.END:
                return "".join(out), lp
            out.append(self.alphabet[c])
            hist = (*hist, c)[-self.order :] if self.order else ()
        return None, lp

    def enumerate_all(self, max_len: int) -> Iterator[tuple[str, float]]:
        """Mọi xâu độ dài ≤ max_len cùng log2 p (chỉ cho bảng chữ cái nhỏ: A^max_len phần tử)."""

        def rec(prefix: list[int], hist: tuple[int, ...], lp: float) -> Iterator[tuple[str, float]]:
            row = self.row(hist)
            yield "".join(self.alphabet[i] for i in prefix), lp + math.log2(row[self.END])
            if len(prefix) == max_len:
                return
            for c in range(self.END):
                nh = (*hist, c)[-self.order :] if self.order else ()
                yield from rec([*prefix, c], nh, lp + math.log2(row[c]))

        yield from rec([], (self.END,) * self.order, 0.0)


# ====================================================================== huấn luyện nhanh bằng numpy (dữ liệu lớn)
def clean_lines(data: bytes, max_len: int = 64) -> tuple[np.ndarray, np.ndarray]:
    """Từ nội dung tệp thô: trả (mảng byte phẳng, độ dài) của các dòng gồm toàn ký tự 0x20..0x7E, 1 ≤ độ dài ≤ max_len.

    Dòng được bỏ chỉ số: trả thêm qua ``starts`` bằng cách người gọi dùng ``line_index``; ở đây gom cả hai.
    """
    arr = np.frombuffer(data, dtype=np.uint8)
    nl = np.flatnonzero(arr == 10)
    starts = np.concatenate(([0], nl + 1))
    ends = np.concatenate((nl, [len(arr)]))
    if starts[-1] >= len(arr):  # dòng rỗng cuối do '\n' cuối tệp
        starts, ends = starts[:-1], ends[:-1]
    # bỏ '\r' cuối dòng
    has_cr = (ends > starts) & (arr[np.maximum(ends - 1, 0)] == 13)
    ends = ends - has_cr
    lens = ends - starts
    bad = ((arr < 0x20) | (arr > 0x7E)).astype(np.int64)
    cs = np.concatenate(([0], np.cumsum(bad)))
    n_bad = cs[ends] - cs[starts]
    keep = (n_bad == 0) & (lens >= 1) & (lens <= max_len)
    return starts[keep].astype(np.int64), lens[keep].astype(np.int64)


def train_numpy(data: bytes, order: int, *, exclude: np.ndarray | None = None, max_len: int = 64) -> tuple[MarkovModel, np.ndarray, np.ndarray]:
    """Huấn luyện mô hình bảng chữ cái ``PRINTABLE`` từ tệp thô, tất định. ``exclude``: chỉ số (trong các dòng hợp lệ)
    bị giữ ra làm tập thử. Trả (mô hình, starts, lens) của *các dòng hợp lệ* (để người gọi lấy tập thử)."""
    model = MarkovModel(order)
    A, END = model.A, model.END
    arr = np.frombuffer(data, dtype=np.uint8)
    starts, lens = clean_lines(data, max_len)
    use = np.ones(len(starts), dtype=bool)
    if exclude is not None:
        use[exclude] = False
    s, l = starts[use], lens[use]
    model.n_train = int(len(s))
    # xử lý theo lô dòng để giới hạn bộ nhớ
    batch = 1_500_000
    for b0 in range(0, len(s), batch):
        sb, lb = s[b0 : b0 + batch], l[b0 : b0 + batch]
        blk = lb + 1 + order  # đệm + ký tự + END
        off = np.concatenate(([0], np.cumsum(blk)))
        total = int(off[-1])
        sym = np.full(total, END, dtype=np.int64)
        # vị trí ký tự thật: off[i] + order + t, t = 0..l_i-1
        rep = np.repeat(np.arange(len(sb)), lb)
        t = np.arange(int(lb.sum())) - np.repeat(np.concatenate(([0], np.cumsum(lb)[:-1])), lb)
        chars = arr[sb[rep] + t].astype(np.int64) - 0x20
        sym[off[rep] + order + t] = chars
        # mục tiêu: mọi vị trí không phải đệm (ký tự thật và END cuối)
        pos_in_blk = np.arange(total) - np.repeat(off[:-1], blk)
        target = np.flatnonzero(pos_in_blk >= order)
        tgt = sym[target]
        for j in range(order + 1):
            ctx = np.zeros(len(target), dtype=np.int64)
            a = 1
            for d in range(1, j + 1):
                ctx += sym[target - d] * a
                a *= A
            flat = ctx * A + tgt
            model.counts[j] += np.bincount(flat, minlength=A ** (j + 1)).reshape(A**j, A).astype(np.uint32)
    model.finalize()
    return model, starts, lens


def line_strings(data: bytes, starts: np.ndarray, lens: np.ndarray, idx: np.ndarray) -> list[str]:
    return [data[int(starts[i]) : int(starts[i] + lens[i])].decode("ascii") for i in idx]


@dataclass(frozen=True)
class HeldOut:
    """Tập thử tách khỏi huấn luyện (chỉ số dòng hợp lệ)."""

    indices: np.ndarray
