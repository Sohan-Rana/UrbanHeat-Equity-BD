"""Pure-numpy statistical building blocks (no geospatial dependencies; unit tested)."""
from __future__ import annotations

import numpy as np
from scipy import stats


def _prep(x, w):
    x = np.asarray(x, dtype=float)
    w = np.asarray(w, dtype=float)
    m = np.isfinite(x) & np.isfinite(w) & (w > 0)
    return x[m], w[m]


def weighted_mean(x, w) -> float:
    x, w = _prep(x, w)
    return float(np.average(x, weights=w)) if x.size else float("nan")


def weighted_quantile(x, w, q: float) -> float:
    """Population-weighted quantile using mid-point cumulative weights."""
    x, w = _prep(x, w)
    if not x.size:
        return float("nan")
    o = np.argsort(x, kind="stable")
    x, w = x[o], w[o]
    c = (np.cumsum(w) - 0.5 * w) / w.sum()
    return float(np.interp(q, c, x))


def weighted_gini(x, w) -> float:
    """Weighted Gini coefficient of a non-negative quantity x with weights w (0 = equality)."""
    x, w = _prep(x, w)
    if x.size == 0 or np.any(x < 0) or np.sum(x * w) <= 0:
        return float("nan")
    o = np.argsort(x, kind="stable")
    x, w = x[o], w[o]
    p = np.cumsum(w) / w.sum()
    L = np.cumsum(x * w) / np.sum(x * w)
    p0 = np.concatenate([[0.0], p[:-1]])
    L0 = np.concatenate([[0.0], L[:-1]])
    return float(1.0 - np.sum((p - p0) * (L + L0)))


def lorenz_curve(x, w):
    """Return (cumulative weight share, cumulative x share), both starting at 0."""
    x, w = _prep(x, w)
    o = np.argsort(x, kind="stable")
    x, w = x[o], w[o]
    p = np.concatenate([[0.0], np.cumsum(w) / w.sum()])
    L = np.concatenate([[0.0], np.cumsum(x * w) / np.sum(x * w)])
    return p, L


def concentration_index(h, w, rank_var, ascending: bool = True) -> float:
    """Concentration index of h with population weights w, ranked by rank_var.

    ascending=True ranks from the lowest rank_var upwards. A positive value means h is
    concentrated among people with HIGH ranks (the end of the ranking).
    For heat equity we call it with rank_var = LST and ascending=False, so the hottest
    people hold the lowest ranks: a positive index means the benefit h (e.g. green access)
    is concentrated among cooler populations.
    """
    h = np.asarray(h, dtype=float)
    w = np.asarray(w, dtype=float)
    r = np.asarray(rank_var, dtype=float)
    m = np.isfinite(h) & np.isfinite(w) & np.isfinite(r) & (w > 0)
    h, w, r = h[m], w[m], r[m]
    if h.size == 0:
        return float("nan")
    order = np.argsort(r if ascending else -r, kind="stable")
    h, w = h[order], w[order]
    W = w.sum()
    rank = (np.cumsum(w) - 0.5 * w) / W
    mu = np.sum(w * h) / W
    if mu == 0:
        return float("nan")
    cov = np.sum(w * (h - mu) * (rank - 0.5)) / W
    return float(2.0 * cov / mu)


def concentration_curve(h, w, rank_var, ascending: bool = True):
    """Return (cumulative population share, cumulative h share) for a concentration curve."""
    h = np.asarray(h, dtype=float)
    w = np.asarray(w, dtype=float)
    r = np.asarray(rank_var, dtype=float)
    m = np.isfinite(h) & np.isfinite(w) & np.isfinite(r) & (w > 0)
    h, w, r = h[m], w[m], r[m]
    order = np.argsort(r if ascending else -r, kind="stable")
    h, w = h[order], w[order]
    p = np.concatenate([[0.0], np.cumsum(w) / w.sum()])
    c = np.concatenate([[0.0], np.cumsum(h * w) / np.sum(h * w)])
    return p, c


def quantile_group_gap(x, w, share: float = 0.2) -> dict:
    """Mean x of the top `share` of the population minus mean x of the bottom `share`."""
    x, w = _prep(x, w)
    if not x.size:
        return {"low_mean": np.nan, "high_mean": np.nan, "gap": np.nan}
    o = np.argsort(x, kind="stable")
    x, w = x[o], w[o]
    cum = (np.cumsum(w) - 0.5 * w) / w.sum()
    low, high = cum <= share, cum > 1.0 - share
    lo = float(np.average(x[low], weights=w[low])) if low.any() else float("nan")
    hi = float(np.average(x[high], weights=w[high])) if high.any() else float("nan")
    return {"low_mean": lo, "high_mean": hi, "gap": hi - lo}


def double_burden(heat, pop, has_access, q: float = 0.75) -> dict:
    """Share of people living in the hottest quartile AND without green/blue access."""
    heat = np.asarray(heat, dtype=float)
    pop = np.asarray(pop, dtype=float)
    acc = np.asarray(has_access, dtype=bool)
    m = np.isfinite(heat) & np.isfinite(pop) & (pop > 0)
    heat, pop, acc = heat[m], pop[m], acc[m]
    total = pop.sum()
    if total == 0:
        return {"threshold": np.nan, "share_city": np.nan, "share_of_hot": np.nan, "share_no_access_city": np.nan}
    thr = weighted_quantile(heat, pop, q)
    hot = heat >= thr
    both = hot & ~acc
    return {
        "threshold": thr,
        "share_city": float(pop[both].sum() / total),
        "share_of_hot": float(pop[both].sum() / pop[hot].sum()) if pop[hot].sum() > 0 else float("nan"),
        "share_no_access_city": float(pop[~acc].sum() / total),
    }


def trend(years, values, min_n: int = 8) -> dict:
    """Theil-Sen slope with Kendall's tau significance (the Mann-Kendall test)."""
    x = np.asarray(years, dtype=float)
    y = np.asarray(values, dtype=float)
    m = np.isfinite(y)
    n = int(m.sum())
    out = {"slope": np.nan, "slope_lo": np.nan, "slope_hi": np.nan, "tau": np.nan, "p_value": np.nan, "n_years": n}
    if n < min_n or np.unique(y[m]).size < 2:
        return out
    slope, _, lo, hi = stats.theilslopes(y[m], x[m])
    tau, p = stats.kendalltau(x[m], y[m])
    out.update(slope=float(slope), slope_lo=float(lo), slope_hi=float(hi), tau=float(tau), p_value=float(p))
    return out
