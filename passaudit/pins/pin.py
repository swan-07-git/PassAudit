"""Đếm mã PIN (F7) bằng chính mô-đun đếm của nhóm: PIN = chính sách một lớp "chữ số", độ dài cố định."""

from __future__ import annotations

from datetime import date
from math import factorial

from passaudit.policy import CharClass, Policy, count_policy

DIGITS = "0123456789"
# Các PIN "dễ đoán" thường gặp (cấu hình được): xuất hiện *bất kỳ đâu* trong PIN thì bị cấm.
COMMON_FORBIDDEN: tuple[str, ...] = ("1234", "4321", "0000", "1111", "2222", "3333", "4444", "5555", "6666",
                                     "7777", "8888", "9999", "2580", "1212", "2000", "1004")


def pin_policy(length: int, *, max_run: int | None = None, forbidden: tuple[str, ...] = ()) -> Policy:
    return Policy((CharClass("chữ số", DIGITS),), length, length, max_run=max_run, forbidden=forbidden)


def count_pins(length: int, *, max_run: int | None = None, forbidden: tuple[str, ...] = ()) -> int:
    """Số PIN độ dài ``length`` thoả: không quá ``max_run`` chữ số giống nhau liên tiếp và không chứa xâu cấm."""
    if max_run is None and not forbidden:
        return int(10**length)
    return count_policy(pin_policy(length, max_run=max_run, forbidden=forbidden), method="dfa").total


def count_distinct_digit_pins(length: int) -> int:
    """PIN không lặp chữ số: 10!/(10−ℓ)! (0 nếu ℓ > 10)."""
    return factorial(10) // factorial(10 - length) if 0 <= length <= 10 else 0


def date_pins_4() -> set[str]:
    """Các PIN 4 chữ số đọc được là ngày tháng hợp lệ DDMM hoặc MMDD (năm nhuận được chấp nhận: 29/02 hợp lệ)."""
    out: set[str] = set()
    for month in range(1, 13):
        for day in range(1, 32):
            try:
                date(2024, month, day)  # 2024 là năm nhuận
            except ValueError:
                continue
            out.add(f"{day:02d}{month:02d}")
            out.add(f"{month:02d}{day:02d}")
    return out


def pin_stats(lengths: tuple[int, ...] = (4, 5, 6, 7, 8)) -> list[dict[str, str | int | float]]:
    """Thống kê theo độ dài (số nguyên lớn dạng chuỗi để JSON không mất chính xác)."""
    rows: list[dict[str, str | int | float]] = []
    for l in lengths:
        total = 10**l
        norun = count_pins(l, max_run=2)
        common = count_pins(l, max_run=2, forbidden=COMMON_FORBIDDEN)
        rows.append({
            "length": l,
            "total": str(total),
            "max_run_2": str(norun),
            "max_run_2_no_common": str(common),
            "distinct_digits": str(count_distinct_digit_pins(l)),
            "fraction_excluded_by_common_rules": 1 - common / total,
        })
    return rows
