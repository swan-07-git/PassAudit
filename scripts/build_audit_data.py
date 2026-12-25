#!/usr/bin/env python
"""Dựng dữ liệu từ điển cho audit (tất định): common_passwords.txt, english_words.txt, vi_syllables.txt.

* common_passwords: 10 000 mật khẩu phổ biến nhất của rockyou (đã là thứ tự tần suất giảm dần) sau khi lọc
  (≥ 3 ký tự, ASCII in được, không khoảng trắng), gập chữ thường, bỏ trùng — chỉ giữ thứ tự xuất hiện đầu tiên.
* english_words: google-10000-english-no-swears (≥ 3 ký tự), thứ tự tần suất của nguồn.
* vi_syllables: các âm tiết Viet74K/Viet11K (cùng cách chọn như vi_wordlist nhưng KHÔNG cắt còn 4096), xếp theo
  số mục từ chứa âm tiết giảm dần.
Chỉ đóng gói dữ liệu dẫn xuất ≤ 10 000 mật khẩu phổ biến (đã công khai rộng rãi), không đóng gói dữ liệu thô.
"""

from __future__ import annotations

import collections
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = Path("/home/claude/data_raw")
OUT = ROOT / "passaudit" / "web" / "data"
LETTERS = re.compile(r"^[a-zàáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]{2,7}$")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    common: list[str] = []
    with (RAW / "rockyou.txt").open("rb") as f:
        for line in f:
            try:
                w = line.rstrip(b"\r\n").decode("utf-8").lower()
            except UnicodeDecodeError:
                continue
            if len(w) < 3 or not w.isascii() or not w.isprintable() or " " in w or w in seen:
                continue
            seen.add(w)
            common.append(w)
            if len(common) == 10_000:
                break
    (OUT / "common_passwords.txt").write_text("\n".join(common) + "\n", encoding="utf-8")
    eng = [w.strip().lower() for w in (RAW / "google10k.txt").read_text(encoding="utf-8").splitlines() if len(w.strip()) >= 3]
    (OUT / "english_words.txt").write_text("\n".join(dict.fromkeys(eng)) + "\n", encoding="utf-8")
    cnt: collections.Counter[str] = collections.Counter()
    for fn in ("Viet74K.txt", "Viet11K.txt"):
        s: set[str] = set()
        for line in (RAW / fn).read_text(encoding="utf-8").splitlines():
            w = unicodedata.normalize("NFC", line.strip()).lower()
            if w and w not in s:
                s.add(w)
                for t in set(w.split()):
                    cnt[t] += 1
    syl = [t for t, _ in sorted(((t, c) for t, c in cnt.items() if LETTERS.match(t)), key=lambda x: (-x[1], x[0]))]
    (OUT / "vi_syllables.txt").write_text("\n".join(syl) + "\n", encoding="utf-8")
    print(len(common), len(set(eng)), len(syl))


if __name__ == "__main__":
    main()
