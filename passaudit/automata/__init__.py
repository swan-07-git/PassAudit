"""Mô-đun ô-tô-mát (T2, Đỗ Hoài Phương): Aho–Corasick đầy đủ và tối thiểu hoá DFA bằng Hopcroft.

API công khai (xem docs/proofs_automata.md):
* ``AhoCorasick``, ``Match`` — tìm đồng thời nhiều mẫu trong O(|văn bản| + #khớp).
"""

from .aho_corasick import AhoCorasick, Match, fold_char, fold_text
from .hopcroft import canonical_form, count_by_length, count_strings, equivalent, minimize, minimize_moore, minimize_policy

__all__ = [
    "AhoCorasick", "Match", "fold_char", "fold_text",
    "canonical_form", "count_by_length", "count_strings", "equivalent", "minimize", "minimize_moore", "minimize_policy",
]
