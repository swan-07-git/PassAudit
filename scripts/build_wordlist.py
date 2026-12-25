#!/usr/bin/env python
"""Dựng passaudit/web/data/vi_wordlist.txt: đúng 4096 âm tiết tiếng Việt (12 bit/âm tiết). Tất định.

Tiêu chí: âm tiết = token tách bằng khoảng trắng trong Viet74K/Viet11K (NFC, chữ thường), chỉ gồm chữ cái
tiếng Việt, dài 2..7 ký tự; xếp theo số mục từ chứa âm tiết đó (đại diện độ phổ biến) giảm dần, hoà thì theo
thứ tự bảng chữ cái (so sánh code point); lấy 4096 âm tiết đầu. (Dữ liệu thô: GPL-2.0, xem data/MANIFEST_passphrase.md.)
"""

from __future__ import annotations

import collections
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = Path("/home/claude/data_raw")
OUT = ROOT / "passaudit" / "web" / "data" / "vi_wordlist.txt"
LETTERS = re.compile(r"^[a-zàáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]{2,7}$")


def main() -> int:
    cnt: collections.Counter[str] = collections.Counter()
    entries = 0
    for fn in ("Viet74K.txt", "Viet11K.txt"):
        seen: set[str] = set()
        for line in (RAW / fn).read_text(encoding="utf-8").splitlines():
            w = unicodedata.normalize("NFC", line.strip()).lower()
            if not w or w in seen:
                continue
            seen.add(w)
            entries += 1
            for t in set(w.split()):
                cnt[t] += 1
    syl = sorted(((t, c) for t, c in cnt.items() if LETTERS.match(t)), key=lambda x: (-x[1], x[0]))
    words = [t for t, _ in syl[:4096]]
    assert len(words) == 4096 and len(set(words)) == 4096
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(words) + "\n", encoding="utf-8")
    print(f"{entries} mục từ → {len(cnt)} token → {len(syl)} âm tiết hợp lệ → ghi {len(words)} vào {OUT}")
    print(f"ngưỡng số mục từ của âm tiết thứ 4096: {syl[4095][1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
