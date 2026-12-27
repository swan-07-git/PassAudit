#!/usr/bin/env python
"""Sinh passaudit/web/data/audit_dict.bin từ ba danh sách từ (chạy lại mỗi khi danh sách thay đổi)."""

from __future__ import annotations

from pathlib import Path

from passaudit.audit.compiled import serialize
from passaudit.audit.engine import AuditData

OUT = Path(__file__).resolve().parent.parent / "passaudit" / "web" / "data" / "audit_dict.bin"


def main() -> None:
    OUT.write_bytes(serialize(AuditData.load()))
    print(f"{OUT.name}: {OUT.stat().st_size:,} byte")


if __name__ == "__main__":
    main()
