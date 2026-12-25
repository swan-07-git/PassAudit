"""Hàm phân phối χ² tự cài đặt phải khớp scipy (chỉ dùng scipy để đối chứng — R1)."""

from __future__ import annotations

import pytest

from passaudit.policy.stats import chi2_sf


def test_basic_values_without_scipy():
    assert chi2_sf(0, 5) == 1.0 and chi2_sf(-3, 5) == 1.0
    assert chi2_sf(3.841458820694124, 1) == pytest.approx(0.05, rel=1e-9)  # mốc χ²₁ 5 %
    assert chi2_sf(18.307038053275146, 10) == pytest.approx(0.05, rel=1e-9)
    with pytest.raises(ValueError):
        chi2_sf(1, 0)


def test_matches_scipy():
    stats = pytest.importorskip("scipy.stats")
    for df in (1, 2, 5, 17, 100, 999, 9999):
        for z in (-3.0, -1.0, -0.2, 0.0, 0.5, 1.0, 2.0, 3.5):
            x = max(1e-9, df + z * (2 * df) ** 0.5)
            ref = float(stats.chi2.sf(x, df))
            assert chi2_sf(x, df) == pytest.approx(ref, rel=1e-7, abs=1e-300), (x, df)
