"""Nguồn mật khẩu đã lộ (dữ liệu công khai cho nghiên cứu) và thứ tự hợp nhất cố định (INTERFACES §1).

Thứ tự: toàn bộ ``xato10m.txt`` theo dòng, rồi ``rockyou.txt`` theo dòng, bỏ trùng, bỏ xâu không phải UTF-8 hợp lệ.
Dữ liệu thô KHÔNG được đóng gói cùng dự án; chỉ bộ lọc dẫn xuất được đóng gói.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

RAW_DIR = Path("/home/claude/data_raw")
SOURCES = ("xato10m.txt", "rockyou.txt")


@dataclass
class CorpusStats:
    taken: int = 0
    duplicates: int = 0
    bad_utf8: int = 0
    empty: int = 0
    per_source: dict[str, int] = field(default_factory=dict)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def iter_unique(limit: int | None, raw_dir: Path = RAW_DIR, stats: CorpusStats | None = None,
                skip_first: int = 0) -> Iterator[bytes]:
    """Sinh tối đa ``limit`` mật khẩu duy nhất (dạng bytes UTF-8) theo thứ tự hợp nhất.

    ``skip_first``: bỏ qua ``skip_first`` xâu duy nhất đầu (để lấy "phần còn lại"); bộ nhớ ~ O(số xâu đã thấy).
    """
    st = stats if stats is not None else CorpusStats()
    seen: set[bytes] = set()
    emitted = 0
    for name in SOURCES:
        with (raw_dir / name).open("rb") as f:
            for line in f:
                raw = line.rstrip(b"\r\n")
                if not raw:
                    st.empty += 1
                    continue
                try:
                    raw.decode("utf-8")
                except UnicodeDecodeError:
                    st.bad_utf8 += 1
                    continue
                if raw in seen:
                    st.duplicates += 1
                    continue
                seen.add(raw)
                emitted += 1
                if emitted <= skip_first:
                    continue
                st.taken += 1
                st.per_source[name] = st.per_source.get(name, 0) + 1
                yield raw
                if limit is not None and st.taken >= limit:
                    return
