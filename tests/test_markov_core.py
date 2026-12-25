"""F5/T5: Markov (chuẩn hoá, huấn luyện numpy = Python thuần), Monte Carlo không chệch, Spearman, cost nguyên."""

from __future__ import annotations

import math
import random

import numpy as np
import pytest
from hypothesis import given, settings, strategies as st

from passaudit.markov import MarkovModel, MonteCarloEstimator, train_numpy
from passaudit.markov.stats import rank_average, spearman, spearman_ci_bootstrap, spearman_ci_fisher

CORPUS = ["ab", "abab", "aab", "ba", "bbb", "abba", "a", "b", "aaab", "baab"] * 5


@settings(max_examples=40, deadline=None, derandomize=True)
@given(st.lists(st.text("abc", min_size=0, max_size=6), min_size=1, max_size=15), st.integers(0, 3))
def test_rows_are_distributions(words, order):
    m = MarkovModel(order, "abc").fit(words)
    for hist in [(), (0,), (1, 2), (2, 2, 0), (3,)]:
        r = m.row(hist)
        assert abs(r.sum() - 1) < 1e-12 and (r > 0).all()


def test_total_probability_converges_to_one():
    m = MarkovModel(2, "ab").fit(CORPUS)
    mass = [sum(2.0**lp for _, lp in m.enumerate_all(L)) for L in (4, 8, 12)]
    assert mass[0] < mass[1] < mass[2] <= 1 + 1e-12 and mass[2] > 0.95


def test_numpy_training_equals_python_training():
    words = ["password", "123456", "Passw0rd!", "abc", "x", "hello world", "ĐÃ BỎ"]  # dòng có ký tự lạ bị bỏ ở cả hai
    data = ("\n".join(words) + "\n").encode()
    for order in (0, 1, 2, 3):
        a, _, _ = train_numpy(data, order)
        b = MarkovModel(order).fit(words)
        assert a.n_train == b.n_train == 6
        for j in range(order + 1):
            assert (a.counts[j] == b.counts[j]).all()
        assert a.log2_prob("password") == pytest.approx(b.log2_prob("password"))


def test_cost_int_tracks_log_prob():
    m = MarkovModel(2).fit(["password", "letmein", "qwerty", "monkey1"] * 3)
    mat = m.cost_matrix()
    for pw in ("password", "monkey1", "zzzzqx9!", ""):
        err = abs(m.cost_int(pw, mat) / 256 + m.log2_prob(pw))
        assert err <= (len(pw) + 1) * 0.5 / 256 + 1e-9
    assert m.cost_int("é", mat) >= 16 * 256


def exact_G(m: MarkovModel, x: str, L: int) -> int:
    lpx = m.log2_prob(x)
    return sum(1 for _, lp in m.enumerate_all(L) if lp > lpx)


def test_monte_carlo_is_unbiased_on_enumerable_model():
    m = MarkovModel(1, "ab").fit(CORPUS)
    L = 7
    for x in ("ab", "abba", "bbb", "aaaaab"):
        g = exact_G(m, x, L)
        nlp = -m.log2_prob(x)
        reps, n = 120, 1500
        vals = [MonteCarloEstimator.from_model(m, n, seed, L).guesses_from_nlp(nlp) for seed in range(reps)]
        mean, se = float(np.mean(vals)), float(np.std(vals, ddof=1)) / math.sqrt(reps)
        assert abs(mean - g) <= 4 * se + 1e-9, (x, g, mean, se)


def test_confidence_interval_coverage_is_reasonable():
    m = MarkovModel(1, "ab").fit(CORPUS)
    x = "abba"
    g, nlp = exact_G(m, x, 7), -m.log2_prob(x)
    hits = 0
    for seed in range(200):
        est = MonteCarloEstimator.from_model(m, 1500, 1000 + seed, 7).estimate(nlp)
        hits += est.ci95[0] <= g <= est.ci95[1]
    assert hits / 200 >= 0.88  # danh nghĩa 95 %; phân phối lệch nên cho phép thấp hơn một chút


def test_exact_when_samples_cover_support():
    """Nếu N rất lớn, Ĝ hội tụ về G (kiểm sai số tương đối nhỏ)."""
    m = MarkovModel(1, "ab").fit(CORPUS)
    x = "bbb"
    est = MonteCarloEstimator.from_model(m, 200_000, 11, 7).guesses_from_nlp(-m.log2_prob(x))
    assert abs(est - exact_G(m, x, 7)) / exact_G(m, x, 7) < 0.05


def test_rank_and_spearman_against_scipy():
    scipy_stats = pytest.importorskip("scipy.stats")
    rng = np.random.default_rng(0)
    for _ in range(20):
        a = rng.integers(0, 30, 200).astype(float)
        b = a + rng.normal(0, 8, 200)
        assert np.allclose(rank_average(a), scipy_stats.rankdata(a))
        assert spearman(a, b) == pytest.approx(scipy_stats.spearmanr(a, b).statistic, abs=1e-12)
    a = rng.normal(size=500)
    b = a + rng.normal(size=500)
    rho = spearman(a, b)
    lo, hi = spearman_ci_bootstrap(a, b, reps=200)
    flo, fhi = spearman_ci_fisher(rho, 500)
    assert lo < rho < hi and flo < rho < fhi and abs(lo - flo) < 0.05 and spearman(a, a) == 1.0
