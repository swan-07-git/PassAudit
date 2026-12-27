"""Tuần tự hoá từ điển + ô-tô-mát Aho–Corasick đã dựng thành một tệp nhị phân (``audit_dict.bin``).

Tiện ích trình duyệt bị Chrome tắt khi nhàn rỗi; dựng lại ô-tô-mát mỗi lần thức dậy tốn hàng chục ms. Vì thế ta
dựng một lần lúc đóng gói rồi chỉ nạp bảng (bên đọc: ``ts/src/compiled.ts``).

Định dạng (little-endian): ``"PADC"``, byte phiên bản = 1, 3 byte 0, u32 độ dài phần đầu; phần đầu JSON UTF-8
(đệm dấu cách cho tròn 4 byte); sau đó với *mỗi* từ điển, lần lượt các mảng int32:
``edge_start[n+1]``, ``edge_char[e]`` (code point, tăng dần trong mỗi nút), ``edge_target[e]``, ``fail[n]``,
``dict_link[n]``, ``end_start[n+1]``, ``end_index[c]``.
"""

from __future__ import annotations

import json
import struct
from array import array

from passaudit.audit.engine import MIN_TOKEN, AuditData

MAGIC = b"PADC"
VERSION = 1


def serialize(data: AuditData) -> bytes:
    """Đóng gói ``data``; kết quả tất định (cùng danh sách từ ⇒ cùng byte)."""
    meta: list[dict[str, object]] = []
    body = array("i")
    for d in data.dictionaries:
        goto, fail, dict_link, own = d.ac.tables()
        words = list(d.ac.patterns)
        edge_start: list[int] = [0]
        edge_char: list[int] = []
        edge_target: list[int] = []
        end_start: list[int] = [0]
        end_index: list[int] = []
        for node, row in enumerate(goto):
            for ch in sorted(row):
                edge_char.append(ord(ch))
                edge_target.append(row[ch])
            edge_start.append(len(edge_char))
            end_index.extend(own[node])
            end_start.append(len(end_index))
        for part in (edge_start, edge_char, edge_target, fail, dict_link, end_start, end_index):
            body.extend(part)
        assert all(len(w) >= MIN_TOKEN for w in words)
        meta.append(
            {
                "name": d.name,
                "words": "\n".join(words),
                "ranks": [d.rank[w] for w in words],
                "nodes": len(goto),
                "edges": len(edge_char),
                "ends": len(end_index),
            }
        )
    head = json.dumps({"dictionaries": meta}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    head += b" " * (-len(head) % 4)
    if body.itemsize != 4:  # pragma: no cover - mọi nền tảng hỗ trợ đều có int 32 bit
        raise RuntimeError("cần int 32 bit")
    if struct.pack("=I", 1) != struct.pack("<I", 1):  # pragma: no cover - máy big-endian
        body.byteswap()
    return MAGIC + bytes([VERSION, 0, 0, 0]) + struct.pack("<I", len(head)) + head + body.tobytes()
