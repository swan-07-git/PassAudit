"""T6/F7: mẫu mở khóa 3×3 — DP khớp DFS vét cạn, tổng chuẩn 389 112, đối xứng, quy tắc nhảy qua điểm."""

from __future__ import annotations

import json
from itertools import permutations
from pathlib import Path

from passaudit.pins import (
    count_patterns_dfs, count_patterns_dp, is_valid_pattern, patterns_by_length, patterns_by_start_class, total_patterns,
)
from passaudit.pins.patterns import SKIP, between, patterns_by_start, start_class, upper_bound_no_jump

FX = Path(__file__).parent / "fixtures"
LITERATURE = {1: 9, 2: 56, 3: 320, 4: 1624, 5: 7152, 6: 26016, 7: 72912, 8: 140704, 9: 140704}


def test_known_counts_and_total():
    assert patterns_by_length() == LITERATURE
    assert total_patterns(4, 9) == 389_112
    assert [count_patterns_dp(l) for l in range(0, 11)] == [0] + list(LITERATURE.values()) + [0]


def test_dp_equals_independent_dfs_all_lengths():
    for l in range(1, 10):
        assert count_patterns_dfs(l) == count_patterns_dp(l)


def test_dp_equals_bruteforce_over_permutations_small():
    """Đối chứng thứ ba, không dùng SKIP: duyệt mọi hoán vị và kiểm 'điểm nguyên nằm giữa' từ toạ độ."""

    def ok(path):
        used = {path[0]}
        for a, b in zip(path, path[1:]):
            (ra, ca), (rb, cb) = divmod(a, 3), divmod(b, 3)
            mids = [(r, c) for r in range(3) for c in range(3) if (r, c) not in ((ra, ca), (rb, cb))
                    and (rb - ra) * (c - ca) == (cb - ca) * (r - ra)
                    and min(ra, rb) <= r <= max(ra, rb) and min(ca, cb) <= c <= max(ca, cb)]
            if any(r * 3 + c not in used for r, c in mids):
                return False
            used.add(b)
        return True

    for l in (2, 3, 4, 5):
        assert sum(ok(p) for p in permutations(range(9), l)) == LITERATURE[l]


def test_skip_table_exactly_eight_pairs_and_symmetric():
    pairs = {(a, b, SKIP[a][b]) for a in range(9) for b in range(a + 1, 9) if SKIP[a][b] >= 0}
    assert pairs == {(0, 2, 1), (0, 6, 3), (0, 8, 4), (1, 7, 4), (2, 6, 4), (2, 8, 5), (3, 5, 4), (6, 8, 7)}
    assert all(SKIP[a][b] == SKIP[b][a] for a in range(9) for b in range(9))
    assert between(0, 5) is None and between(1, 8) is None and between(0, 4) is None


def test_rule_examples():
    assert not is_valid_pattern([0, 2])  # nhảy qua 1 chưa dùng
    assert is_valid_pattern([1, 0, 2])  # 0→2 qua 1 đã dùng
    assert is_valid_pattern([0, 5]) and is_valid_pattern([1, 8])  # không có điểm nguyên ở giữa
    assert not is_valid_pattern([0, 8]) and is_valid_pattern([4, 0, 8]) and is_valid_pattern([0, 4, 8])
    assert not is_valid_pattern([0, 0]) and not is_valid_pattern([]) and not is_valid_pattern([9])


def test_symmetry_and_start_classes():
    by = patterns_by_start()
    for l in range(1, 10):
        assert len({by[p][l] for p in (0, 2, 6, 8)}) == 1  # 4 góc bằng nhau
        assert len({by[p][l] for p in (1, 3, 5, 7)}) == 1  # 4 cạnh bằng nhau
        assert sum(by[p][l] for p in range(9)) == LITERATURE[l]
    cls = patterns_by_start_class()
    assert {start_class(p) for p in range(9)} == {"góc", "cạnh", "tâm"}
    assert cls["góc"][4] + cls["cạnh"][4] + cls["tâm"][4] == 1624


def test_upper_bound_and_fixture():
    assert upper_bound_no_jump(4) == 3024 and all(upper_bound_no_jump(l) >= LITERATURE[l] for l in range(1, 10))
    fx = json.loads((FX / "patterns_cases.json").read_text())
    assert fx["total_4_9"] == 389_112
    assert {int(k): v for k, v in fx["by_length"].items()} == LITERATURE
    assert all(is_valid_pattern(c["points"]) == c["valid"] for c in fx["cases"]) and len(fx["cases"]) >= 90
