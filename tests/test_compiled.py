"""audit_dict.bin (nạp bởi tiện ích) phải khớp danh sách từ hiện tại."""

from __future__ import annotations

import json
import struct

from passaudit.audit.compiled import MAGIC, serialize
from passaudit.audit.engine import DATA_DIR, AuditData


def test_file_is_up_to_date() -> None:
    assert (DATA_DIR / "audit_dict.bin").read_bytes() == serialize(AuditData.load()), "chạy scripts/build_dictbin.py"


def test_layout_of_small_dictionary() -> None:
    blob = serialize(AuditData.from_lists(["abc", "bcd", "ab"], ["xyz"], ["mật"]))
    assert blob[:4] == MAGIC and blob[4] == 1
    size = struct.unpack("<I", blob[8:12])[0]
    assert size % 4 == 0
    meta = json.loads(blob[12 : 12 + size])["dictionaries"]
    assert [m["words"].split("\n") for m in meta] == [["abc", "bcd"], ["xyz"], ["mật", "mat"]]
    n_int = sum((m["nodes"] + 1) + 2 * m["edges"] + 2 * m["nodes"] + (m["nodes"] + 1) + m["ends"] for m in meta)
    assert len(blob) == 12 + size + 4 * n_int
