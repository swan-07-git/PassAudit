"""Tối thiểu hoá DFA bằng thuật toán Hopcroft (T2, phần của Đỗ Hoài Phương).

Đặc tả (M1): cho DFA ``A = (Q, Σ, δ, q0, F)`` *có thể từng phần* (thiếu khoá = chuyển vào trạng thái chết, theo
quy ước ``ExplicitDFA``), ``minimize(A)`` trả về DFA có *ít trạng thái nhất* chấp nhận cùng ngôn ngữ, đã bỏ trạng
thái chết và đánh số chuẩn tắc (BFS từ q0 theo thứ tự ký tự tăng dần), nên hai DFA tương đương cho ra hai kết quả
*giống hệt nhau* (so sánh bằng ``==``).

Thuật toán (Hopcroft 1971) — tinh chỉnh phân hoạch với mẹo "nửa nhỏ hơn":
  P ← {F, Q∖F};  W ← {khối nhỏ hơn}
  lặp: lấy A khỏi W; với mỗi ký tự c: X = δ_c^{-1}(A);  với mỗi khối Y bị X cắt thực sự:
       tách Y thành Y∩X và Y∖X;  nếu Y ∈ W thì thay bằng cả hai, không thì thêm khối nhỏ hơn vào W.
Độ phức tạp O(|Q||Σ| log |Q|): mỗi (c, q) được xử lý khi khối chứa q là "nửa nhỏ" lấy ra khỏi W, mà kích thước
khối chứa q giảm một nửa mỗi lần như vậy ⇒ ≤ log₂|Q| lần (docs/proofs_automata.md §2).
"""

from __future__ import annotations

from collections import deque

from passaudit.policy.automaton import ExplicitDFA, compile_explicit
from passaudit.policy.schema import Policy

__all__ = [
    "minimize",
    "minimize_moore",
    "minimize_policy",
    "canonical_form",
    "equivalent",
    "count_by_length",
    "count_strings",
]


# ------------------------------------------------------------------ chuẩn bị: DFA đầy đủ trên các trạng thái với tới được
def _complete(dfa: ExplicitDFA) -> tuple[list[str], list[list[int]], list[bool], int]:
    """Trả về (bảng chữ cái đã sắp, δ đầy đủ dạng mảng, accepting, chỉ số trạng thái chết = n-1 hoặc -1).

    Chỉ giữ trạng thái với tới được từ q0; thêm đúng một trạng thái chết (cuối cùng) nếu thiếu chuyển.
    """
    chars = sorted(set(dfa.alphabet))
    seen = {dfa.start: 0}
    order = [dfa.start]
    dq = deque([dfa.start])
    while dq:
        p = dq.popleft()
        for c in chars:
            q = dfa.delta[p].get(c)
            if q is not None and q not in seen:
                seen[q] = len(order)
                order.append(q)
                dq.append(q)
    n = len(order)
    need_dead = any(dfa.delta[p].get(c) is None for p in order for c in chars)
    dead = n if need_dead else -1
    size = n + (1 if need_dead else 0)
    delta = [[dead] * len(chars) for _ in range(size)]
    for new, p in enumerate(order):
        for ci, c in enumerate(chars):
            q = dfa.delta[p].get(c)
            if q is not None:
                delta[new][ci] = seen[q]
    if need_dead:
        delta[dead] = [dead] * len(chars)
    acc = [dfa.accepting[p] for p in order] + ([False] if need_dead else [])
    return chars, delta, acc, dead


def _rebuild(chars: list[str], delta: list[list[int]], acc: list[bool], block_of: list[int], n_blocks: int,
             start_state: int, dead_state: int, alphabet: str) -> ExplicitDFA:
    """Dựng DFA thương theo ``block_of``; bỏ khối chết (khối không chấp nhận mà chỉ đi vào chính nó);
    đánh số chuẩn tắc bằng BFS theo thứ tự ký tự."""
    # đại diện mỗi khối
    rep = [-1] * n_blocks
    for q, b in enumerate(block_of):
        if rep[b] < 0:
            rep[b] = q
    # khối chết: không chấp nhận và mọi chuyển đều quay về chính nó
    dead_blocks = {
        b for b in range(n_blocks)
        if not acc[rep[b]] and all(block_of[delta[rep[b]][ci]] == b for ci in range(len(chars)))
    }
    sb = block_of[start_state]
    if sb in dead_blocks:  # ngôn ngữ rỗng
        return ExplicitDFA(alphabet, [{}], [False], 0)
    num = {sb: 0}
    order = [sb]
    dq = deque([sb])
    while dq:
        b = dq.popleft()
        for ci in range(len(chars)):
            t = block_of[delta[rep[b]][ci]]
            if t not in dead_blocks and t not in num:
                num[t] = len(order)
                order.append(t)
                dq.append(t)
    out_delta: list[dict[str, int]] = []
    for b in order:
        d: dict[str, int] = {}
        for ci, c in enumerate(chars):
            t = block_of[delta[rep[b]][ci]]
            if t not in dead_blocks:
                d[c] = num[t]
        out_delta.append(d)
    return ExplicitDFA("".join(chars), out_delta, [acc[rep[b]] for b in order], 0)


# ------------------------------------------------------------------ Hopcroft
def minimize(dfa: ExplicitDFA) -> ExplicitDFA:
    """DFA tối thiểu (không có trạng thái chết) của ``dfa``; O(|Q||Σ| log |Q|)."""
    chars, delta, acc, dead = _complete(dfa)
    n, k = len(acc), len(chars)
    if k == 0:  # Σ rỗng: ngôn ngữ ⊆ {ε}
        return ExplicitDFA("", [{}], [acc[0]], 0)
    # danh sách chuyển ngược: inv[c][q] = các p có δ(p,c) = q
    inv: list[list[list[int]]] = [[[] for _ in range(n)] for _ in range(k)]
    for p in range(n):
        row = delta[p]
        for ci in range(k):
            inv[ci][row[ci]].append(p)

    # phân hoạch ban đầu {F, Q∖F} (bỏ khối rỗng)
    blocks: list[set[int]] = [{q for q in range(n) if acc[q]}, {q for q in range(n) if not acc[q]}]
    blocks = [b for b in blocks if b]
    block_of = [0] * n
    for bi, b in enumerate(blocks):
        for q in b:
            block_of[q] = bi
    in_w = [False] * len(blocks)
    work: list[int] = []
    if len(blocks) == 2:
        small = 0 if len(blocks[0]) <= len(blocks[1]) else 1
        work.append(small)
        in_w[small] = True
    elif len(blocks) == 1:
        pass  # mọi trạng thái cùng loại ⇒ đã tối thiểu theo phân hoạch (mọi q đều nhận hoặc đều không)

    while work:
        a = work.pop()
        in_w[a] = False
        members = list(blocks[a])  # sao chép: blocks[a] có thể bị tách trong vòng lặp
        for ci in range(k):
            touched: dict[int, list[int]] = {}
            invc = inv[ci]
            for q in members:
                for p in invc[q]:
                    touched.setdefault(block_of[p], []).append(p)
            for y, moved in touched.items():
                size_y = len(blocks[y])
                if len(moved) == size_y:
                    continue  # X chứa trọn Y ⇒ không tách
                # tách: phần bị X chạm (moved) thành khối mới; phần còn lại giữ chỉ số y
                blocks[y].difference_update(moved)  # O(|moved|) ≤ |δ_c^{-1}(A)|: đã được tính vào chi phí của A
                new_id = len(blocks)
                blocks.append(set(moved))
                in_w.append(False)
                for q in moved:
                    block_of[q] = new_id
                if in_w[y]:
                    work.append(new_id)
                    in_w[new_id] = True
                else:
                    pick = y if len(blocks[y]) <= len(moved) else new_id
                    work.append(pick)
                    in_w[pick] = True
    return _rebuild(chars, delta, acc, block_of, len(blocks), 0, dead, dfa.alphabet)


# ------------------------------------------------------------------ Moore (đối chứng, O(|Q|²|Σ|))
def minimize_moore(dfa: ExplicitDFA) -> ExplicitDFA:
    """Tối thiểu hoá bằng tinh chỉnh Moore (lặp đến khi phân hoạch ổn định); dùng để đối chứng Hopcroft."""
    chars, delta, acc, dead = _complete(dfa)
    n, k = len(acc), len(chars)
    if k == 0:
        return ExplicitDFA("", [{}], [acc[0]], 0)
    cls = [1 if a else 0 for a in acc]
    count = len(set(cls))
    while True:
        sig: dict[tuple[int, ...], int] = {}
        new = [0] * n
        for q in range(n):
            key = (cls[q], *(cls[delta[q][ci]] for ci in range(k)))
            new[q] = sig.setdefault(key, len(sig))
        if len(sig) == count:
            cls = new
            break
        count, cls = len(sig), new
    return _rebuild(chars, delta, acc, cls, count, 0, dead, dfa.alphabet)


def canonical_form(dfa: ExplicitDFA) -> ExplicitDFA:
    """Dạng chuẩn tắc = DFA tối thiểu đã đánh số BFS (hai DFA cùng ngôn ngữ ⇒ cùng dạng)."""
    return minimize(dfa)


def _same(a: ExplicitDFA, b: ExplicitDFA) -> bool:
    return a.delta == b.delta and a.accepting == b.accepting and a.start == b.start


def equivalent(a: ExplicitDFA, b: ExplicitDFA) -> bool:
    """a và b chấp nhận cùng ngôn ngữ ⇔ dạng chuẩn tắc trùng nhau (bảng chữ cái dùng chung được hợp nhất)."""
    alphabet = "".join(sorted(set(a.alphabet) | set(b.alphabet)))
    a2 = ExplicitDFA(alphabet, a.delta, a.accepting, a.start)
    b2 = ExplicitDFA(alphabet, b.delta, b.accepting, b.start)
    return _same(minimize(a2), minimize(b2))


# ------------------------------------------------------------------ đếm trên DFA
def count_by_length(dfa: ExplicitDFA, max_len: int) -> list[int]:
    """c[ℓ] = số xâu độ dài ℓ được chấp nhận, ℓ = 0..max_len (DP trên vectơ, O(max_len·|E|))."""
    n = dfa.n_states
    vec = [0] * n
    vec[dfa.start] = 1
    out: list[int] = []
    for _ in range(max_len + 1):
        out.append(sum(v for q, v in enumerate(vec) if dfa.accepting[q]))
        nxt = [0] * n
        for p, v in enumerate(vec):
            if v:
                for q in dfa.delta[p].values():
                    nxt[q] += v
        vec = nxt
    return out


def count_strings(dfa: ExplicitDFA, lo: int, hi: int) -> int:
    """Tổng số xâu có độ dài trong [lo, hi] được chấp nhận."""
    return sum(count_by_length(dfa, hi)[lo : hi + 1])


def minimize_policy(policy: Policy, *, max_states: int = 5_000) -> ExplicitDFA:
    """DFA tường minh của chính sách (``compile_explicit``) rồi tối thiểu hoá bằng Hopcroft."""
    return minimize(compile_explicit(policy, max_states=max_states))
