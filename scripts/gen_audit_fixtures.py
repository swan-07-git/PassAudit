#!/usr/bin/env python
"""Sinh tests/fixtures/audit_cases.json — nguồn chân lý cho bản TypeScript (tất định)."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from passaudit.audit import analyze  # noqa: E402

OUT = ROOT / "tests" / "fixtures" / "audit_cases.json"


def passwords() -> list[str]:
    rng = random.Random(20261224)
    common = [w for w in (ROOT / "passaudit/web/data/common_passwords.txt").read_text(encoding="utf-8").split("\n") if w]
    hand = [
        "password", "123456", "qwerty", "iloveyou", "p@ssw0rd", "P@ssw0rd!", "Passw0rd", "PASSWORD", "PaSsWoRd", "letmein",
        "qwertyuiop", "asdfghjkl", "zxcvbnm", "1qaz2wsx", "qazwsxedc", "!QAZ2wsx", "Qwerty123", "q1w2e3r4", "poiuytrewq",
        "25122026", "24/12/2026", "1990-05-17", "17.05.90", "170590", "19900517", "05171990", "2026", "1985", "31/02/2020",
        "abcdef", "abcdefgh", "ABCDEFG", "987654", "13579", "0123456789", "aaaaaa", "abababab", "abcabcabc", "121212", "zzzz",
        "matkhau", "matkhau123", "MậtKhẩu", "yêuem", "yêuem2000", "anhyeuem", "toiyeuvietnam", "Nguyễn Văn A", "đẹptrai", "xinchao",
        "correcthorsebatterystaple", "Tr0ub4dor&3", "xK#9vLm2$qZ!", "x", "xx", "xxx", "", " ", "a b c", "mật khẩu mạnh nhất",
        "😀😀😀😀", "pässwörd", "ПАРОЛЬ", "密码123456", "e\u0301e\u0301e\u0301", "Ａｂｃ１２３", "\u0130stanbul", "ǅǅǅ",
        "\t\n", "p" * 3, "a" * 60, "ab" * 40, "1" * 200, "".join(chr(33 + i % 90) for i in range(200)),
        "Summer2024!", "Welcome1", "admin", "root", "toor", "changeme", "football", "monkey", "dragon", "sunshine",
    ]
    words = common[:120]
    out = list(hand) + words
    leet = {"a": "@", "e": "3", "i": "1", "o": "0", "s": "$", "t": "7"}
    for w in rng.sample(common[:2000], 45):
        out.append("".join(leet.get(c, c) if rng.random() < 0.6 else c for c in w))
        out.append(w.capitalize() + str(rng.choice([1, 12, 123, 2024, 2026])))
        out.append(w.upper() if rng.random() < 0.5 else w + "!")
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*()-_=+"
    for _ in range(40):
        out.append("".join(rng.choice(alphabet) for _ in range(rng.randint(4, 24))))
    rows = ["qwertyuiop", "asdfghjkl", "zxcvbnm", "1234567890"]
    for _ in range(15):
        r = rng.choice(rows)
        a = rng.randint(0, 3)
        out.append(r[a : a + rng.randint(3, 7)] + str(rng.randint(0, 99)))
    for d in range(1, 29, 3):
        out.append(f"{d:02d}{(d % 12) + 1:02d}{rng.choice([1990, 2003, 2026])}")
        out.append(f"{d}-{(d % 12) + 1}-{rng.choice([85, 99, 2010])}")
    seen: set[str] = set()
    uniq = [p for p in out if not (p in seen or seen.add(p))]
    return uniq


def main() -> None:
    cases = []
    for pw in passwords():
        r = analyze(pw)
        pats = sorted({(p.type, p.i, p.j) for p in r.patterns})
        cases.append({
            "password": pw, "patterns": [list(t) for t in pats], "guesses_log10": round(r.guesses_log10, 3),
            "score": r.score, "warnings": r.warnings, "sequence": [[p.type, p.i, p.j] for p in r.sequence],
            "cardinality": r.cardinality, "length": r.length,
        })
    OUT.write_text(json.dumps(cases, ensure_ascii=False) + "\n", encoding="utf-8")
    print(len(cases), "ca ->", OUT)


if __name__ == "__main__":
    main()
