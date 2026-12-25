"""Audit mật khẩu cục bộ (F3) — bản tham chiếu Python. Đặc tả chính xác: docs/AUDIT_SPEC.md.

Quy trình: chuẩn hoá NFC, tách thành dãy code point; sinh các *mẫu ứng viên* (từ điển, leet, bàn phím, ngày, lặp,
dãy); chọn đường phủ có số đoán nhỏ nhất bằng quy hoạch động (trong miền log10, tối đa LMAX mẫu); đổi ra điểm 0–4.
Mọi số đoán tính trong miền log10 để không tràn số (94^200 ≈ 10^395).
"""

from __future__ import annotations

import math
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from passaudit.automata import AhoCorasick

DATA_DIR = Path(__file__).resolve().parent.parent / "web" / "data"
REF_YEAR = 2026
LMAX = 16
PENALTY_LOG10 = 4.0  # D = 10^4 (phạt mỗi mẫu thêm)
MIN_TOKEN = 3
LEET_A = {"@": "a", "4": "a", "8": "b", "(": "c", "3": "e", "6": "g", "0": "o", "$": "s", "5": "s", "7": "t", "+": "t",
          "2": "z", "1": "i", "!": "i", "|": "i"}
LEET_B = {**LEET_A, "1": "l", "!": "l", "|": "l"}
SCORE_BOUNDS = (3.0, 6.0, 8.0, 10.0)  # log10 số đoán: <3→0, <6→1, <8→2, <10→3, còn lại 4

_ROWS = ("`1234567890-=", "qwertyuiop[]\\", "asdfghjkl;'", "zxcvbnm,./")
_SHIFT = ("~!@#$%^&*()_+", "QWERTYUIOP{}|", 'ASDFGHJKL:"', "ZXCVBNM<>?")
_OFFSET4 = (0, 6, 7, 9)  # vị trí x (đơn vị 1/4 phím) của phím đầu mỗi hàng


def _build_keyboard() -> tuple[dict[str, tuple[int, int, bool]], dict[tuple[int, int], set[tuple[int, int]]], float]:
    pos: dict[str, tuple[int, int, bool]] = {}
    for y, (row, sh) in enumerate(zip(_ROWS, _SHIFT)):
        for i, (a, b) in enumerate(zip(row, sh)):
            pos[a] = (y, _OFFSET4[y] + 4 * i, False)
            pos[b] = (y, _OFFSET4[y] + 4 * i, True)
    keys = sorted({(y, x) for y, x, _ in pos.values()})
    adj: dict[tuple[int, int], set[tuple[int, int]]] = {k: set() for k in keys}
    for (y1, x1) in keys:
        for (y2, x2) in keys:
            if (y1, x1) == (y2, x2):
                continue
            dx = abs(x1 - x2)
            if (y1 == y2 and dx == 4) or (abs(y1 - y2) == 1 and dx < 4):
                adj[(y1, x1)].add((y2, x2))
    avg_deg = sum(len(v) for v in adj.values()) / len(adj)
    return pos, adj, avg_deg


KB_POS, KB_ADJ, KB_AVG_DEG = _build_keyboard()
KB_KEYS = len(KB_ADJ)


# ------------------------------------------------------------------ tiện ích
def comb_f(n: int, k: int) -> float:
    """C(n, k) dạng số thực bằng nhân dần (bản TypeScript dùng đúng vòng lặp này)."""
    if k < 0 or k > n:
        return 0.0
    k = min(k, n - k)
    r = 1.0
    for i in range(1, k + 1):
        r = r * (n - k + i) / i
    return r


def log10_add(a: float, b: float) -> float:
    hi, lo = (a, b) if a >= b else (b, a)
    return hi + math.log10(1.0 + 10.0 ** (lo - hi))


def log10_factorial(n: int) -> float:
    return sum(math.log10(i) for i in range(2, n + 1))


def fold_char(ch: str) -> str:
    low = ch.lower()
    return low if len(low) == 1 else ch


def strip_marks(s: str) -> str:
    d = unicodedata.normalize("NFD", s).replace("đ", "d").replace("Đ", "D")
    return unicodedata.normalize("NFC", "".join(c for c in d if unicodedata.category(c) != "Mn"))


def case_mult(token: str) -> float:
    letters = [c for c in token if c.isalpha()]
    up = sum(1 for c in letters if c != fold_char(c))
    lo = len(letters) - up
    if up == 0:
        return 1.0
    if (up == 1 and token[0] != fold_char(token[0])) or lo == 0:
        return 2.0
    return max(2.0, sum(comb_f(up + lo, i) for i in range(1, min(up, lo) + 1)))


def cardinality(s: str) -> int:
    c = 0
    if any("a" <= ch <= "z" for ch in s):
        c += 26
    if any("A" <= ch <= "Z" for ch in s):
        c += 26
    if any("0" <= ch <= "9" for ch in s):
        c += 10
    if any(ch.isascii() and not ch.isalnum() for ch in s):
        c += 33
    if any(not ch.isascii() for ch in s):
        c += 100
    return max(c, 1)


# ------------------------------------------------------------------ dữ liệu
@dataclass
class _Dict:
    name: str
    ac: AhoCorasick
    rank: dict[str, int]


@dataclass
class AuditData:
    dictionaries: list[_Dict] = field(default_factory=list)

    @classmethod
    def from_lists(cls, passwords: list[str], english: list[str], vietnamese: list[str]) -> "AuditData":
        out = cls()
        for name, words in (("passwords", passwords), ("english", english)):
            rank: dict[str, int] = {}
            for i, w in enumerate(words):
                rank.setdefault(w, i + 1)
            out.dictionaries.append(_Dict(name, AhoCorasick([w for w in rank if len(w) >= MIN_TOKEN], casefold=True), rank))
        vr: dict[str, int] = {}
        for i, w in enumerate(vietnamese):
            vr.setdefault(w, i + 1)
        for i, w in enumerate(vietnamese):
            s = strip_marks(w)
            if s != w and (s not in vr or vr[s] > i + 1):
                vr[s] = i + 1
        out.dictionaries.append(_Dict("vietnamese", AhoCorasick([w for w in vr if len(w) >= MIN_TOKEN], casefold=True), vr))
        return out

    @classmethod
    def load(cls, data_dir: Path = DATA_DIR) -> "AuditData":
        def read(name: str) -> list[str]:
            return [w for w in (data_dir / name).read_text(encoding="utf-8").split("\n") if w]

        return cls.from_lists(read("common_passwords.txt"), read("english_words.txt"), read("vi_syllables.txt"))


@lru_cache(maxsize=1)
def default_data() -> AuditData:
    return AuditData.load()


# ------------------------------------------------------------------ mẫu ứng viên
@dataclass(frozen=True)
class Pattern:
    type: str
    i: int
    j: int  # bao gồm hai đầu
    token: str
    log10_guesses: float
    extra: tuple[tuple[str, Any], ...] = ()

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"type": self.type, "i": self.i, "j": self.j, "token": self.token,
                             "guesses_log10": round(self.log10_guesses, 3)}
        d.update(dict(self.extra))
        return d


def dictionary_matches(chars: str, data: AuditData) -> list[Pattern]:
    out: list[Pattern] = []
    plain = chars
    for d in data.dictionaries:
        for m in d.ac.find_all(plain):
            tok = chars[m.start : m.end_exclusive]
            r = d.rank[fold_text(m.pattern)] if fold_text(m.pattern) in d.rank else d.rank[m.pattern]
            g = math.log10(r) + math.log10(case_mult(tok))
            out.append(Pattern("dictionary", m.start, m.end_exclusive - 1, tok, g, (("dictionary", d.name), ("rank", r))))
    for tag, table in (("a", LEET_A), ("b", LEET_B)):
        un = "".join(table.get(fold_char(c), c) for c in chars)
        if un == chars.lower() and un == "".join(fold_char(c) for c in chars):
            continue
        for d in data.dictionaries:
            for m in d.ac.find_all(un):
                tok = chars[m.start : m.end_exclusive]
                subs = sum(1 for k in range(m.start, m.end_exclusive) if fold_char(chars[k]) in table and table[fold_char(chars[k])] != fold_char(chars[k]))
                if subs == 0:
                    continue
                key = fold_text(m.pattern)
                r = d.rank[key] if key in d.rank else d.rank[m.pattern]
                g = math.log10(r) + math.log10(case_mult(tok)) + subs * math.log10(2.0)
                out.append(Pattern("leet", m.start, m.end_exclusive - 1, tok, g,
                                   (("dictionary", d.name), ("rank", r), ("subs", subs), ("map", tag))))
    return out


def fold_text(s: str) -> str:
    return "".join(fold_char(c) for c in s)


def keyboard_matches(chars: str) -> list[Pattern]:
    out: list[Pattern] = []
    n = len(chars)
    i = 0
    while i < n - 1:
        j = i
        turns = 1
        last_dir: tuple[int, int] | None = None
        while j + 1 < n and chars[j] in KB_POS and chars[j + 1] in KB_POS:
            a, b = KB_POS[chars[j]], KB_POS[chars[j + 1]]
            ka, kb = (a[0], a[1]), (b[0], b[1])
            if kb not in KB_ADJ[ka]:
                break
            d = (kb[0] - ka[0], kb[1] - ka[1])
            if last_dir is not None and d != last_dir:
                turns += 1
            last_dir = d
            j += 1
        if j - i + 1 >= MIN_TOKEN:
            tok = chars[i : j + 1]
            length = len(tok)
            total = 0.0
            for L in range(2, length + 1):
                for t in range(1, min(turns, L - 1) + 1):
                    total += comb_f(L - 1, t - 1) * KB_KEYS * KB_AVG_DEG**t
            shifted = sum(1 for c in tok if KB_POS[c][2])
            unshifted = length - shifted
            if shifted:
                total *= 2.0 if unshifted == 0 else max(2.0, sum(comb_f(length, k) for k in range(1, min(shifted, unshifted) + 1)))
            out.append(Pattern("keyboard", i, j, tok, math.log10(total), (("turns", turns), ("shifted", shifted))))
            i = j
        else:
            i = max(j, i + 1)
    return out


def _valid_date(day: int, month: int) -> bool:
    return 1 <= month <= 12 and 1 <= day <= (29 if month == 2 else 30 if month in (4, 6, 9, 11) else 31)


def _year_of(s: str) -> int:
    v = int(s)
    return v if len(s) == 4 else (1900 + v if v >= 50 else 2000 + v)


def date_matches(chars: str) -> list[Pattern]:
    n = len(chars)
    best: dict[tuple[int, int], tuple[float, str, int, bool]] = {}

    def offer(i: int, j: int, fmt: str, year: int, sep: bool) -> None:
        g = math.log10(365.0 * max(abs(year - REF_YEAR), 20)) + (math.log10(4.0) if sep else 0.0)
        cur = best.get((i, j))
        if cur is None or g < cur[0] - 1e-12:
            best[(i, j)] = (g, fmt, year, sep)

    def digits(a: int, b: int) -> bool:
        return all("0" <= c <= "9" for c in chars[a:b])

    for i in range(n):
        if not ("0" <= chars[i] <= "9"):
            continue
        # năm đơn lẻ
        if i + 4 <= n and digits(i, i + 4) and 1900 <= int(chars[i : i + 4]) <= 2099:
            y = int(chars[i : i + 4])
            cur = best.get((i, i + 3))
            g = math.log10(max(abs(y - REF_YEAR), 20))
            if cur is None or g < cur[0]:
                best[(i, i + 3)] = (g, "year", y, False)
        # không dấu ngăn: 6 hoặc 8 chữ số
        for ln in (6, 8):
            if i + ln <= n and digits(i, i + ln):
                s = chars[i : i + ln]
                yl = 2 if ln == 6 else 4
                for fmt, (di, mi, yi) in (("dmy", (0, 2, 4)), ("mdy", (2, 0, 4)), ("ymd", (yl + 2, yl, 0))):
                    if fmt == "ymd":
                        y_s, m_s, d_s = s[:yl], s[yl : yl + 2], s[yl + 2 : yl + 4]
                    else:
                        d_s = s[di : di + 2] if fmt == "dmy" else s[2:4]
                        m_s = s[mi : mi + 2] if fmt == "dmy" else s[0:2]
                        y_s = s[4:]
                    if _valid_date(int(d_s), int(m_s)):
                        y = _year_of(y_s)
                        if len(y_s) == 4 and not 1900 <= y <= 2099:
                            continue
                        offer(i, i + ln - 1, fmt, y, False)
        # có dấu ngăn: g1 sep g2 sep g3 với g1,g2 ∈ {1,2} chữ số hoặc (4,1|2,1|2)
        for l1 in (1, 2, 4):
            p = i + l1
            if p >= n or not digits(i, p) or chars[p] not in "-/._ ":
                continue
            sep = chars[p]
            for l2 in (1, 2):
                q = p + 1 + l2
                if q >= n or not digits(p + 1, q) or chars[q] != sep:
                    continue
                for l3 in (2, 4):
                    e = q + 1 + l3
                    if e > n or not digits(q + 1, e):
                        continue
                    a, b, c = chars[i:p], chars[p + 1 : q], chars[q + 1 : e]
                    if l1 == 4:
                        if l3 == 4:
                            continue
                        if _valid_date(int(c), int(b)) and 1900 <= int(a) <= 2099 and l3 in (1, 2):
                            offer(i, e - 1, "ymd", int(a), True)
                    elif l3 in (2, 4):
                        y = _year_of(c)
                        if l3 == 4 and not 1900 <= y <= 2099:
                            continue
                        if _valid_date(int(a), int(b)):
                            offer(i, e - 1, "dmy", y, True)
                        if _valid_date(int(b), int(a)):
                            offer(i, e - 1, "mdy", y, True)
    return [Pattern("date", i, j, chars[i : j + 1], g, (("format", fmt), ("year", y), ("separator", sep)))
            for (i, j), (g, fmt, y, sep) in sorted(best.items())]


def repeat_matches(chars: str) -> list[Pattern]:
    out: list[Pattern] = []
    n = len(chars)
    for i in range(n):
        for u in range(1, (n - i) // 2 + 1):
            if chars[i : i + u] != chars[i + u : i + 2 * u]:
                continue
            k = 2
            while chars[i + (k - 1) * u : i + k * u] == chars[i + k * u : i + (k + 1) * u] and i + (k + 1) * u <= n:
                k += 1
            unit = chars[i : i + u]
            g = u * math.log10(cardinality(unit)) + math.log10(k)
            out.append(Pattern("repeat", i, i + u * k - 1, chars[i : i + u * k], g, (("unit", unit), ("times", k))))
            break
    return [p for p in out if p.j - p.i + 1 >= MIN_TOKEN]


def sequence_matches(chars: str) -> list[Pattern]:
    out: list[Pattern] = []
    n = len(chars)
    i = 0
    while i < n - 1:
        if not (chars[i].isascii() and chars[i].isalnum()):
            i += 1
            continue
        delta = ord(chars[i + 1]) - ord(chars[i]) if chars[i + 1].isascii() and chars[i + 1].isalnum() else 0
        if not (1 <= abs(delta) <= 5):
            i += 1
            continue
        j = i + 1
        while j + 1 < n and chars[j + 1].isascii() and chars[j + 1].isalnum() and ord(chars[j + 1]) - ord(chars[j]) == delta:
            j += 1
        if j - i + 1 >= MIN_TOKEN:
            first = chars[i]
            base = 4.0 if first in "azAZ019" else (10.0 if first.isdigit() else 26.0)
            if delta < 0:
                base *= 2
            out.append(Pattern("sequence", i, j, chars[i : j + 1], math.log10(base * (j - i + 1)), (("step", delta),)))
        i = j
    return out


# ------------------------------------------------------------------ quy hoạch động và kết quả
def best_cover(n: int, cands: list[Pattern], card: int) -> tuple[float, list[Pattern]]:
    """Đường phủ [0, n) tối thiểu hoá l!·Π g + D^(l−1) (miền log10); bruteforce là mẫu nhiều ký tự liên tục."""
    if n == 0:
        return 0.0, []
    INF = float("inf")
    bf = math.log10(card)
    ends: list[list[Pattern]] = [[] for _ in range(n)]
    for p in cands:
        ends[p.j].append(p)
    opt = [[INF] * (LMAX + 1) for _ in range(n + 1)]
    bfv = [[INF] * (LMAX + 1) for _ in range(n + 1)]
    back: dict[tuple[int, int], tuple[str, Pattern | None, int]] = {}
    bfsrc: dict[tuple[int, int], str] = {}
    opt[0][0] = 0.0
    for k in range(1, n + 1):
        for l in range(1, LMAX + 1):
            a = opt[k - 1][l - 1] + bf  # bruteforce mới bắt đầu ở k−1
            b = bfv[k - 1][l] + bf  # kéo dài bruteforce trước
            if a <= b:
                bfv[k][l], src = a, "new"
            else:
                bfv[k][l], src = b, "ext"
            bfsrc[(k, l)] = src
            best, how, pat, prev = bfv[k][l], "bf_" + src, None, -1
            for p in ends[k - 1]:
                v = opt[p.i][l - 1] + p.log10_guesses
                if v < best - 1e-12:
                    best, how, pat, prev = v, "pat", p, p.i
            opt[k][l] = best
            back[(k, l)] = (how, pat, prev)
    best_total, best_l = INF, 0
    for l in range(1, LMAX + 1):
        if opt[n][l] == INF:
            continue
        total = log10_add(log10_factorial(l) + opt[n][l], PENALTY_LOG10 * (l - 1))
        if total < best_total - 1e-12:
            best_total, best_l = total, l
    # truy vết
    seq: list[Pattern] = []
    k, l = n, best_l
    while k > 0:
        how, pat, prev = back[(k, l)]
        if how == "pat" and pat is not None:
            seq.append(pat)
            k, l = prev, l - 1
        else:
            # lùi qua chuỗi bruteforce: tìm đầu đoạn
            end = k
            while True:
                if bfsrc[(k, l)] == "ext":
                    k -= 1
                else:
                    k -= 1
                    l -= 1
                    break
            seq.append(Pattern("bruteforce", k, end - 1, "", (end - k) * bf, ()))
    seq.reverse()
    return best_total, seq


def score_of(log10_guesses: float) -> int:
    for s, bound in enumerate(SCORE_BOUNDS):
        if log10_guesses < bound:
            return s
    return 4


def crack_time_text(log10_guesses: float, rate_per_s: float) -> str:
    log_sec = log10_guesses - math.log10(rate_per_s)
    if log_sec < 0:
        return "dưới 1 giây"
    units = ((60.0, "giây"), (3600.0, "phút"), (86400.0, "giờ"), (31 * 86400.0, "ngày"), (365 * 86400.0, "tháng"))
    prev = 1.0
    for limit, name in units:
        if log_sec < math.log10(limit):
            return f"{int(10.0**log_sec / prev)} {name}"
        prev = limit
    log_years = log_sec - math.log10(365 * 86400.0)
    if log_years < 2:
        return f"{int(10.0**log_years)} năm"
    if log_years < 6:
        return "hơn 100 năm"
    return "hàng triệu năm trở lên"


@dataclass
class AuditResult:
    length: int
    cardinality: int
    guesses_log10: float
    score: int
    patterns: list[Pattern]
    sequence: list[Pattern]
    warnings: list[str]
    crack_time: dict[str, str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "length": self.length, "cardinality": self.cardinality, "guesses_log10": round(self.guesses_log10, 3),
            "score": self.score, "patterns": [p.to_dict() for p in self.patterns],
            "sequence": [p.to_dict() for p in self.sequence], "warnings": self.warnings, "crack_time": self.crack_time,
        }


def analyze(password: str, data: AuditData | None = None) -> AuditResult:
    data = data or default_data()
    chars = unicodedata.normalize("NFC", password)
    n = len(chars)
    card = cardinality(chars)
    cands = (dictionary_matches(chars, data) if n else []) + (keyboard_matches(chars) if n else []) \
        + (date_matches(chars) if n else []) + (repeat_matches(chars) if n else []) + (sequence_matches(chars) if n else [])
    cands = [p for p in cands if p.j - p.i + 1 >= 3 or p.type == "date"]
    cands.sort(key=lambda p: (p.i, p.j, p.type, p.log10_guesses, p.extra))
    total, seq = best_cover(n, cands, card)
    types = {p.type for p in seq}
    warns: set[str] = set()
    for p in seq:
        if p.type == "dictionary" and dict(p.extra).get("dictionary") == "passwords" and p.j - p.i + 1 == n:
            warns.add("top100_password" if dict(p.extra)["rank"] <= 100 else "common_password")
    for t in ("dictionary", "leet", "keyboard", "date", "repeat", "sequence"):
        if t in types:
            warns.add(t)
    if n < 8:
        warns.add("short")
    if n and all("0" <= c <= "9" for c in chars):
        warns.add("digits_only")
    ct = {"online_1e4": crack_time_text(total, 1e4), "offline_1e10": crack_time_text(total, 1e10)}
    return AuditResult(n, card, total, score_of(total) if n else 0, cands, seq, sorted(warns), ct)
