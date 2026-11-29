"""Unit tests on tiny hand-calculable arrays. These test the code, not the study results."""
import numpy as np

from urbanheat import metrics as M


def test_gini_equality_is_zero():
    assert abs(M.weighted_gini([5, 5, 5, 5], [1, 2, 3, 4])) < 1e-12


def test_gini_two_point_case():
    assert abs(M.weighted_gini([0, 1], [1, 1]) - 0.5) < 1e-12


def test_gini_rejects_negative():
    assert np.isnan(M.weighted_gini([-1, 2], [1, 1]))


def test_weighted_quantile_median():
    assert abs(M.weighted_quantile([1, 2, 3], [1, 1, 1], 0.5) - 2) < 1e-12


def test_concentration_index_known_value():
    assert abs(M.concentration_index([0, 1], [1, 1], [1, 2], ascending=True) - 0.5) < 1e-12


def test_concentration_index_sign_flips_with_direction():
    up = M.concentration_index([0, 1], [1, 1], [1, 2], ascending=True)
    down = M.concentration_index([0, 1], [1, 1], [1, 2], ascending=False)
    assert abs(up + down) < 1e-12


def test_quantile_gap():
    g = M.quantile_group_gap(np.arange(1, 11), np.ones(10), 0.2)
    assert abs(g["low_mean"] - 1.5) < 1e-12 and abs(g["high_mean"] - 9.5) < 1e-12 and abs(g["gap"] - 8) < 1e-12


def test_double_burden_all_covered_is_zero():
    d = M.double_burden([1, 2, 3, 4], [1, 1, 1, 1], [True] * 4)
    assert d["share_city"] == 0


def test_double_burden_hot_uncovered():
    d = M.double_burden([1, 2, 3, 4], [1, 1, 1, 1], [True, True, True, False])
    assert d["share_city"] > 0 and d["share_no_access_city"] == 0.25


def test_trend_recovers_slope():
    yrs = np.arange(2015, 2026)
    t = M.trend(yrs, 30 + 0.2 * (yrs - 2015), 8)
    assert abs(t["slope"] - 0.2) < 1e-9 and t["p_value"] < 0.001


def test_trend_needs_enough_years():
    assert np.isnan(M.trend([1, 2, 3], [1, 2, 3], 8)["slope"])


def test_curves_start_at_zero_end_at_one():
    p, L = M.lorenz_curve([1, 2, 3], [1, 1, 1])
    assert p[0] == 0 and L[0] == 0 and abs(p[-1] - 1) < 1e-12 and abs(L[-1] - 1) < 1e-12
