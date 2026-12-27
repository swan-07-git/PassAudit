"""Aho–Corasick đầy đủ (T2, phần của Đỗ Hoài Phương): tìm đồng thời mọi lần xuất hiện của nhiều mẫu.

Đặc tả hình thức (M1)
---------------------
Cho dãy mẫu P = (p_0, …, p_{k-1}) trên bảng chữ cái Σ (mỗi ký tự là một *code point* Unicode) và văn bản
T ∈ Σ*. Tập khớp là

    M(T) = { (i, j, r) : 0 ≤ i < j ≤ |T|,  p_r ≠ ε,  T[i:j] = p_r }.

``find_all`` trả về *đúng* M(T): mọi lần xuất hiện, kể cả chồng lấn (``aba`` trong ``ababa``) và lồng nhau
(``he`` nằm trong ``she``); mẫu trùng nhau (hai chỉ số cùng một xâu) cho hai phần tử khác chỉ số.
Mẫu rỗng *bị loại một cách rõ ràng* (xâu rỗng khớp tại mọi vị trí nên không mang thông tin), nhưng chỉ số
của các mẫu còn lại *giữ nguyên theo vị trí trong dãy đầu vào* (``empty_indices`` ghi lại chỉ số bị loại).

Cấu trúc (Aho & Corasick, 1975)
-------------------------------
* Trạng thái = tiền tố của một mẫu (nút của trie); bảng ``goto`` là dict ký tự → nút con.
* ``fail(u)`` = hậu tố *thực sự* dài nhất của u mà vẫn là tiền tố của một mẫu; dựng bằng BFS theo độ sâu.
* ``dict_link(u)`` = nút gần nhất trên chuỗi ``fail(u), fail²(u), …`` có mẫu kết thúc tại đó (liên kết
  "output-suffix"/"dictionary link"); 0 nghĩa là không có (gốc không bao giờ kết thúc mẫu vì mẫu rỗng bị loại).
* ``step(s, c)`` đi theo ``goto`` nếu có, không thì lùi theo ``fail`` — O(1) *khấu hao* trên một lần đọc liên tục.

Bất biến và độ phức tạp được chứng minh ở docs/proofs_automata.md §1: sau khi đọc x, trạng thái là hậu tố dài
nhất của x thuộc Pref(P); dựng O(Σ|p|); khớp O(|T| + #khớp), không phụ thuộc |Σ|.

Gập hoa/thường (``casefold=True``)
----------------------------------
Dùng đúng quy tắc của ``Policy.fold``: từng ký tự ``c`` ↦ ``c.lower()`` nếu kết quả vẫn là *một* ký tự, ngược lại
giữ nguyên. Phép gập này *bảo toàn độ dài* nên chỉ số khớp trên văn bản đã gập chính là chỉ số trên văn bản gốc.
Không dùng ``str.casefold()`` (``ß`` ↦ ``ss`` làm lệch chỉ số). Hệ quả: ``İ`` (U+0130) không bị gập.
Mô-đun *không chuẩn hoá Unicode*: văn bản NFD (``e`` + dấu) không khớp mẫu NFC (``ế``); người gọi tự chuẩn hoá
(``unicodedata.normalize``) trước khi dựng/khớp nếu cần.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import TYPE_CHECKING, Iterable, Iterator, Literal

if TYPE_CHECKING:  # tránh phụ thuộc vòng/nặng khi chỉ dùng AC thuần
    from passaudit.policy.automaton import ExplicitDFA

__all__ = ["AhoCorasick", "Match", "fold_char", "fold_text"]


def fold_char(ch: str) -> str:
    """Gập hoa→thường theo từng ký tự, bảo toàn độ dài (cùng quy tắc ``Policy.fold``)."""
    low = ch.lower()
    return low if len(low) == 1 else ch


def fold_text(s: str) -> str:
    """Áp ``fold_char`` lên từng ký tự; luôn có ``len(fold_text(s)) == len(s)``."""
    if s.isascii():  # đường nhanh: với ASCII, lower() là ánh xạ 1–1 từng ký tự
        return s.lower()
    return "".join(map(fold_char, s))


@dataclass(frozen=True, slots=True, order=True)
class Match:
    """Một lần khớp: ``text[start:end_exclusive]`` khớp mẫu thứ ``index`` (chỉ số theo dãy đầu vào).

    ``pattern`` là mẫu *nguyên văn* như người dùng truyền vào (trước khi gập hoa/thường).
    """

    start: int
    end_exclusive: int
    pattern: str
    index: int

    @property
    def end_inclusive(self) -> int:
        """Chỉ số ký tự cuối (bao gồm), tiện cho các bộ nhận diện dùng khoảng đóng ``i..j``."""
        return self.end_exclusive - 1


class AhoCorasick:
    """Ô-tô-mát Aho–Corasick cho tập mẫu hữu hạn.

    >>> ac = AhoCorasick(["he", "she", "his", "hers"])
    >>> [(m.start, m.end_exclusive, m.pattern) for m in ac.find_all("ushers")]
    [(1, 4, 'she'), (2, 4, 'he'), (2, 6, 'hers')]
    """

    __slots__ = (
        "_casefold",
        "_patterns",
        "_empty",
        "_goto",
        "_fail",
        "_own",
        "_dict_link",
        "_bad",
        "_depth",
    )

    def __init__(self, patterns: Iterable[str], *, casefold: bool = False) -> None:
        if isinstance(patterns, (str, bytes)):
            raise TypeError("`patterns` phải là một dãy các xâu, không phải một xâu đơn")
        pats = tuple(patterns)
        for i, p in enumerate(pats):
            if not isinstance(p, str):
                raise TypeError(f"mẫu #{i} phải là str, nhận {type(p).__name__}")
        self._casefold = casefold
        self._patterns: tuple[str, ...] = pats
        self._empty: tuple[int, ...] = tuple(i for i, p in enumerate(pats) if p == "")

        # --- trie: nút mới được đánh số theo thứ tự tạo (trùng với policy.automaton._AhoCorasick) ---
        goto: list[dict[str, int]] = [{}]
        depth: list[int] = [0]
        ending: dict[int, list[int]] = {}  # nút → chỉ số các mẫu kết thúc đúng tại nút (mẫu trùng ⇒ nhiều chỉ số)
        for idx, p in enumerate(pats):
            if not p:
                continue
            node = 0
            for ch in fold_text(p) if casefold else p:
                nxt = goto[node].get(ch)
                if nxt is None:
                    nxt = len(goto)
                    goto.append({})
                    depth.append(depth[node] + 1)
                    goto[node][ch] = nxt
                node = nxt
            ending.setdefault(node, []).append(idx)
        n = len(goto)
        own: list[tuple[int, ...]] = [tuple(ending.get(v, ())) for v in range(n)]

        # --- liên kết fail + dictionary link bằng BFS theo độ sâu ---
        fail = [0] * n
        dict_link = [0] * n
        queue: deque[int] = deque(goto[0].values())  # độ sâu 1: fail = gốc
        while queue:
            u = queue.popleft()
            fu = fail[u]
            dict_link[u] = fu if own[fu] else dict_link[fu]  # fu nông hơn u nên đã xử lý xong
            for ch, v in goto[u].items():
                f = fu
                while f and ch not in goto[f]:
                    f = fail[f]
                fail[v] = goto[f].get(ch, 0)
                queue.append(v)

        self._goto = goto
        self._fail = fail
        self._own = own
        self._dict_link = dict_link
        self._depth = depth
        self._bad: list[bool] = [bool(own[v]) or dict_link[v] != 0 for v in range(n)]

    # ------------------------------------------------------------------ thuộc tính
    @property
    def patterns(self) -> tuple[str, ...]:
        """Các mẫu nguyên văn theo thứ tự đầu vào (kể cả mẫu rỗng đã bị loại)."""
        return self._patterns

    @property
    def empty_indices(self) -> tuple[int, ...]:
        """Chỉ số các mẫu rỗng đã bị loại."""
        return self._empty

    @property
    def casefold(self) -> bool:
        return self._casefold

    @property
    def n_states(self) -> int:
        """Số trạng thái = số tiền tố khác nhau (kể cả ε) của các mẫu (sau gập)."""
        return len(self._goto)

    @property
    def start_state(self) -> int:
        return 0

    def is_bad(self, state: int) -> bool:
        """True ⇔ có một mẫu là hậu tố của xâu đã đọc (xâu ứng với ``state`` kết thúc bằng một mẫu)."""
        return self._bad[state]

    def depth(self, state: int) -> int:
        """Độ dài xâu ứng với trạng thái (độ sâu trong trie)."""
        return self._depth[state]

    def matches_at(self, state: int) -> tuple[int, ...]:
        """Chỉ số mọi mẫu là hậu tố của xâu ứng với ``state`` (dài trước, mẫu trùng theo chỉ số tăng)."""
        own, dlink = self._own, self._dict_link
        v = state if own[state] else dlink[state]
        out: list[int] = []
        while v:
            out.extend(own[v])
            v = dlink[v]
        return tuple(out)

    def tables(self) -> tuple[list[dict[str, int]], list[int], list[int], list[tuple[int, ...]]]:
        """Bảng đã dựng ``(goto, fail, dict_link, own)`` để tuần tự hoá (xem ``passaudit.audit.compiled``). Chỉ đọc."""
        return self._goto, self._fail, self._dict_link, self._own

    # ------------------------------------------------------------------ chuyển trạng thái
    def step(self, state: int, ch: str) -> int:
        """δ(state, ch): trạng thái sau khi đọc thêm ký tự ``ch`` (một code point). O(1) khấu hao."""
        if len(ch) != 1:
            raise ValueError(f"step cần đúng một ký tự, nhận {ch!r}")
        if self._casefold:
            ch = fold_char(ch)
        goto, fail = self._goto, self._fail
        while True:
            nxt = goto[state].get(ch)
            if nxt is not None:
                return nxt
            if state == 0:
                return 0
            state = fail[state]

    # ------------------------------------------------------------------ tìm kiếm
    def iter_matches(self, text: str) -> Iterator[Match]:
        """Sinh lần lượt mọi khớp. Thứ tự: ``end_exclusive`` tăng; cùng điểm cuối thì mẫu dài trước;
        cùng một xâu mẫu (trùng) thì chỉ số tăng. Thời gian O(|text| + #khớp)."""
        goto, fail, own, dlink, pats = self._goto, self._fail, self._own, self._dict_link, self._patterns
        if self._casefold:
            text = fold_text(text)
        state = 0
        for i, ch in enumerate(text):
            while True:
                nxt = goto[state].get(ch)
                if nxt is not None:
                    state = nxt
                    break
                if state == 0:
                    break
                state = fail[state]
            v = state if own[state] else dlink[state]
            end = i + 1
            while v:  # mỗi nút duyệt ở đây có ≥ 1 mẫu kết thúc ⇒ chi phí tính vào #khớp
                for idx in own[v]:
                    p = pats[idx]
                    yield Match(end - len(p), end, p, idx)
                v = dlink[v]

    def find_all(self, text: str) -> list[Match]:
        """Mọi khớp (kể cả chồng lấn/lồng nhau) trong O(|text| + #khớp)."""
        return list(self.iter_matches(text))

    def contains_any(self, text: str) -> bool:
        """True ⇔ có ít nhất một mẫu xuất hiện trong ``text`` (dừng ngay khi gặp khớp đầu tiên)."""
        goto, fail, bad = self._goto, self._fail, self._bad
        if self._casefold:
            text = fold_text(text)
        state = 0
        for ch in text:
            while True:
                nxt = goto[state].get(ch)
                if nxt is not None:
                    state = nxt
                    break
                if state == 0:
                    break
                state = fail[state]
            if bad[state]:
                return True
        return False

    # ------------------------------------------------------------------ sang DFA tường minh
    def to_dfa(self, alphabet: str, *, language: Literal["avoids", "contains"] = "avoids") -> ExplicitDFA:
        """DFA *đầy đủ* trên ``alphabet`` (ký tự thô; khi ``casefold`` thì gập trước khi chuyển).

        * ``"avoids"``: ngôn ngữ các xâu *không chứa* mẫu nào; trạng thái "xấu" bị bỏ (thiếu khoá = chết) —
          đúng quy ước của ``compile_explicit``. Mọi trạng thái còn lại đều chấp nhận.
        * ``"contains"``: ngôn ngữ Σ* P Σ* ; mọi cung vào trạng thái xấu được dồn vào một trạng thái hấp thụ
          chấp nhận (chỉ thêm nếu có trạng thái xấu).

        Dùng để đưa AC vào ``minimize`` và để đối chiếu ngôn ngữ.
        """
        from passaudit.policy.automaton import ExplicitDFA  # nhập muộn: AC không phụ thuộc gói policy khi chạy thuần

        if language not in ("avoids", "contains"):
            raise ValueError("language phải là 'avoids' hoặc 'contains'")
        n = len(self._goto)
        raw = list(dict.fromkeys(alphabet))  # bỏ trùng, giữ thứ tự
        folded = {c: (fold_char(c) if self._casefold else c) for c in raw}
        # δ đầy đủ trên các ký tự (đã gập) của bảng chữ cái; xử lý theo độ sâu tăng dần để δ(fail(v)) có sẵn
        chars = sorted(set(folded.values()))
        full: list[dict[str, int]] = [{} for _ in range(n)]
        for v in sorted(range(n), key=self._depth.__getitem__):
            row = full[v]
            for ch in chars:
                nxt = self._goto[v].get(ch)
                row[ch] = nxt if nxt is not None else (0 if v == 0 else full[self._fail[v]][ch])
        bad = self._bad
        keep = [v for v in range(n) if not bad[v]]
        newid = {v: i for i, v in enumerate(keep)}  # gốc luôn không xấu ⇒ newid[0] == 0
        has_bad = len(keep) < n
        sink = len(keep)
        delta: list[dict[str, int]] = []
        for v in keep:
            d: dict[str, int] = {}
            for c in raw:
                t = full[v][folded[c]]
                if bad[t]:
                    if language == "contains":
                        d[c] = sink
                else:
                    d[c] = newid[t]
            delta.append(d)
        if language == "avoids":
            return ExplicitDFA("".join(raw), delta, [True] * len(keep), 0)
        accepting = [False] * len(keep)
        if has_bad:
            delta.append({c: sink for c in raw})
            accepting.append(True)
        return ExplicitDFA("".join(raw), delta, accepting, 0)

    def __repr__(self) -> str:
        n_pat = len(self._patterns) - len(self._empty)
        return f"AhoCorasick(patterns={n_pat}, states={self.n_states}, casefold={self._casefold})"
