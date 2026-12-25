#!/usr/bin/env python
"""Sinh passaudit/web/data/pins_stats.json (F7): thống kê PIN và mẫu mở khóa, tính bằng mô-đun Python (nguồn chân lý)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from passaudit.pins.patterns import count_patterns_dfs, patterns_by_length, patterns_by_start_class, total_patterns  # noqa: E402
from passaudit.pins.pin import COMMON_FORBIDDEN, date_pins_4, pin_stats  # noqa: E402


def main() -> None:
    by = patterns_by_length(9)
    for l in range(1, 8):  # đối chứng DFS độc lập (độ dài ≤ 7 chạy nhanh)
        assert count_patterns_dfs(l) == by[l]
    out = {
        "pins": pin_stats(),
        "date_pins_4": len(date_pins_4()),
        "common_forbidden": list(COMMON_FORBIDDEN),
        "patterns_by_length": {str(k): v for k, v in by.items()},
        "patterns_total_4_9": total_patterns(4, 9),
        "patterns_by_start_class": {k: {str(l): c for l, c in v.items()} for k, v in patterns_by_start_class().items()},
    }
    assert out["patterns_total_4_9"] == 389112
    p = ROOT / "passaudit" / "web" / "data" / "pins_stats.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("ghi", p, "— tổng mẫu 4–9:", out["patterns_total_4_9"])


if __name__ == "__main__":
    main()
