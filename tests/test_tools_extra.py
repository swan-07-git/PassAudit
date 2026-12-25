"""Kiểm thử công cụ dựng dữ liệu: hợp nhất nguồn mật khẩu, chọn m/k, xuất mô hình cho trình duyệt."""

from __future__ import annotations

import json

import numpy as np

from passaudit.bloom import corpus, sizing
from passaudit.markov import MarkovModel, MonteCarloEstimator
from passaudit.markov.export import build_rank_table, guesses_log10_from_table, write_browser_files


def test_corpus_merges_in_fixed_order_and_skips_bad_lines(tmp_path):
    (tmp_path / "xato10m.txt").write_bytes(b"abc\n\nabc\n\xff\xfe\nzzz\r\n")
    (tmp_path / "rockyou.txt").write_bytes(b"zzz\nqqq\nabc\nkkk\n")
    st = corpus.CorpusStats()
    assert list(corpus.iter_unique(None, tmp_path, st)) == [b"abc", b"zzz", b"qqq", b"kkk"]
    assert (st.taken, st.duplicates, st.bad_utf8, st.empty) == (4, 3, 1, 1)
    assert st.per_source == {"xato10m.txt": 2, "rockyou.txt": 2}
    assert list(corpus.iter_unique(2, tmp_path)) == [b"abc", b"zzz"]
    assert list(corpus.iter_unique(None, tmp_path, skip_first=3)) == [b"kkk"]
    assert len(corpus.sha256_file(tmp_path / "rockyou.txt")) == 64


def test_sizing_fits_the_byte_limit():
    s = sizing.choose(10_000_000, 20_000_000)
    assert (s.m, s.k) == (159_999_744, 11)
    rows = sizing.table(1_000_000, (1_000_000, 2_000_000))
    assert all(r["file_bytes"] <= lim for r, lim in zip(rows, (1_000_000, 2_000_000)))
    assert rows[1]["fpr_theory"] < rows[0]["fpr_theory"]


def test_browser_export_roundtrip(tmp_path):
    model = MarkovModel(2, "ab").fit(["ab", "aab", "abab", "b", "ba"] * 3)
    est = MonteCarloEstimator.from_model(model, 2000, seed=5, max_len=12)
    table = write_browser_files(model, est, tmp_path)
    saved = json.loads((tmp_path / "markov_rank_table.json").read_text(encoding="utf-8"))
    mat = np.frombuffer((tmp_path / "markov_model.bin").read_bytes(), dtype="<u2").reshape(9, 3)
    assert np.array_equal(mat, model.cost_matrix()) and saved["model"]["alphabet"] == "ab"
    assert saved["costs"] == sorted(saved["costs"]) and saved["log10_guesses"] == sorted(saved["log10_guesses"])
    assert table["costs"] == saved["costs"]
    lo, hi = saved["costs"][0], saved["costs"][-1]
    values = [guesses_log10_from_table(saved, c) for c in (0, lo, (lo + hi) // 2, hi, hi + 1000)]
    assert values == sorted(values) and values[0] == 0.0
    assert build_rank_table(est, knots=10)["n_samples"] == 2000


def test_order_other_than_two_is_rejected(tmp_path):
    import pytest

    model = MarkovModel(1, "ab").fit(["ab"])
    with pytest.raises(ValueError):
        write_browser_files(model, MonteCarloEstimator.from_model(model, 100, seed=1), tmp_path)
