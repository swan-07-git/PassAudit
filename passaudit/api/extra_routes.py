"""Các điểm cuối bổ sung (PIN, mẫu mở khóa, cụm từ, nghiệm thu). KHÔNG có điểm cuối nào nhận mật khẩu cần chấm.

Chỉ trả về dữ liệu tính từ tham số không nhạy cảm (độ dài, số từ) hoặc dữ liệu tĩnh đã sinh sẵn.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from passaudit.passphrase import passphrase_entropy_bits
from passaudit.pins.patterns import count_patterns_dp, patterns_by_length, total_patterns
from passaudit.pins.pin import count_distinct_digit_pins, count_pins, pin_stats

DATA_DIR = Path(__file__).resolve().parent.parent / "web" / "data"
router = APIRouter(prefix="/api", tags=["pins", "passphrase", "meta"])


@router.get("/pins/stats")
def pins_stats() -> dict[str, Any]:
    """Thống kê PIN 4–8 chữ số (số nguyên lớn dạng chuỗi)."""
    return {"rows": pin_stats()}


@router.get("/pins/count")
def pins_count(
    length: int = Query(ge=1, le=64),
    max_run: int | None = Query(default=None, ge=1, le=64),
) -> dict[str, Any]:
    """Số PIN độ dài ``length`` với giới hạn lặp tuỳ chọn (đếm bằng ô-tô-mát tích)."""
    return {"length": length, "max_run": max_run, "count": str(count_pins(length, max_run=max_run)),
            "distinct_digits": str(count_distinct_digit_pins(length))}


@router.get("/pins/patterns")
def pins_patterns(length: int | None = Query(default=None, ge=1, le=9)) -> dict[str, Any]:
    """Số mẫu mở khóa Android 3×3 theo độ dài (quy hoạch động); tổng độ dài 4–9 = 389 112."""
    by = patterns_by_length(9)
    if length is not None:
        return {"length": length, "count": count_patterns_dp(length)}
    return {"by_length": {str(k): v for k, v in by.items()}, "total_4_9": total_patterns(4, 9)}


@router.get("/passphrase/entropy")
def passphrase_entropy(
    words: int = Query(ge=1, le=32),
    add_digit: bool = False,
    strip_diacritics: bool = False,
) -> dict[str, Any]:
    """Entropy (bit) của cụm mật khẩu tiếng Việt với các tuỳ chọn. Không sinh cụm từ ở máy chủ."""
    return {"words": words, "wordlist_size": 4096, "entropy_bits": passphrase_entropy_bits(
        words, add_digit=add_digit, strip_diacritics=strip_diacritics)}


@router.get("/meta/acceptance")
def acceptance() -> dict[str, Any]:
    """Bảng nghiệm thu (dữ liệu tĩnh sinh bởi scripts/build_acceptance.py)."""
    p = DATA_DIR / "acceptance.json"
    if not p.is_file():
        raise HTTPException(status_code=404, detail="chưa sinh acceptance.json (chạy scripts/build_acceptance.py)")
    data: dict[str, Any] = json.loads(p.read_text(encoding="utf-8"))
    return data
