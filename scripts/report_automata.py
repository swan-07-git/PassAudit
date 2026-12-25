#!/usr/bin/env python
"""T2: số trạng thái ô-tô-mát tích trước/sau tối thiểu hoá Hopcroft; đối chứng số đếm và thuật toán Moore.

Ghi reports/automata_states.md (tất định; thời gian đo chỉ tham khảo).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from passaudit.automata import count_strings, equivalent, minimize, minimize_moore  # noqa: E402
from passaudit.policy import CharClass, Policy, compile_explicit, count_policy  # noqa: E402

LOW, UP, DIG = "abcdefghij", "ABCDEFGHIJ", "0123456789"


def main() -> None:
    cl = (CharClass("thường", LOW), CharClass("hoa", UP), CharClass("số", DIG))
    cases = [
        ("3 lớp bắt buộc, ℓ 4..8", Policy(cl, 4, 8)),
        ("+ lặp ≤ 2", Policy(cl, 4, 8, max_run=2)),
        ("+ cấm 'ab'", Policy(cl, 4, 8, max_run=2, forbidden=("ab",))),
        ("+ cấm 'abc','cab','123'", Policy(cl, 4, 8, max_run=2, forbidden=("abc", "cab", "123"))),
        ("cấm 'aa','aab','ab' (mẫu lồng nhau), không lớp bắt buộc", Policy((CharClass("x", "abc", required=False),), 1, 8, forbidden=("aa", "aab", "ab"))),
        ("cấm 'ac','bc' (hai tiền tố tương đương ⇒ gộp được)", Policy((CharClass("x", "abcd", required=False),), 1, 8, forbidden=("ac", "bc"))),
        ("cấm 'aax','bbx','ccx'", Policy((CharClass("x", "abcx", required=False),), 1, 10, forbidden=("aax", "bbx", "ccx"))),
    ]
    rows = ["# T2 — Ô-tô-mát tích và tối thiểu hoá Hopcroft", "", "Sinh bởi `scripts/report_automata.py`.", "",
            "| Chính sách | trạng thái trước | sau Hopcroft | = Moore? | số đếm khớp `count_policy`? | Hopcroft (ms) |",
            "|---|---:|---:|---|---|---:|"]
    for name, pol in cases:
        d = compile_explicit(pol, max_states=5000)
        t = time.perf_counter()
        m = minimize(d)
        ms = (time.perf_counter() - t) * 1000
        moore = minimize_moore(d)
        same = m.n_states == moore.n_states and equivalent(m, moore) and equivalent(m, d)
        total = count_strings(m, pol.min_length, pol.max_length)
        ref = count_policy(pol).total
        rows.append(f"| {name} | {d.n_states} | {m.n_states} | {'có' if same else 'KHÔNG'} | {'có' if total == ref else 'KHÔNG'} ({ref:,}) | {ms:.1f} |")
        assert same and total == ref
    rows += ["", "Nhận xét trung thực: với các chính sách có lớp bắt buộc + giới hạn lặp, ô-tô-mát tích sinh bởi bộ biên dịch đã tối thiểu",
             "(mỗi ký tự cuối khác nhau cho một tương lai khác nhau), nên Hopcroft không giảm thêm; việc gộp chỉ xảy ra khi có các tiền tố",
             "cấm tương đương nhau (hai dòng cuối)."]
    (ROOT / "reports" / "automata_states.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("\n".join(rows))


if __name__ == "__main__":
    main()
