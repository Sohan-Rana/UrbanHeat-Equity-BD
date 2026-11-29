"""Main analysis: unit-level exposure, green access, inequality metrics, trends and hotspots."""
from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio import features

from . import config as C
from . import green as G
from . import io_utils as IO
from . import metrics as M
from . import units as U


def _bc(idx, w, n):
    return np.bincount(idx, weights=w, minlength=n)


def _div(a, b):
    out = np.full(a.shape, np.nan)
    np.divide(a, b, out=out, where=b > 0)
    return out


def _hotspots(units, values):
    """Getis-Ord Gi* on unit values using k-nearest-neighbour weights between centroids."""
    from esda.getisord import G_Local
    from libpysal.weights import KNN

    vals = values.dropna()
    res = pd.DataFrame(index=values.index, columns=["gi_z", "gi_p", "hotspot_class"], dtype=object)
    res["hotspot_class"] = "no reliable data"
    if len(vals) < 10:
        return res
    sub = units.set_index("unit_idx").loc[vals.index]
    pts = gpd.GeoDataFrame(geometry=sub.geometry.centroid.values, index=sub.index, crs=units.crs)
    w = KNN.from_dataframe(pts, k=min(C.GISTAR_K, len(pts) - 1))
    g = G_Local(vals.to_numpy(), w, transform="R", star=True, permutations=C.GISTAR_PERMUTATIONS, seed=C.RANDOM_SEED)
    from scipy.stats import false_discovery_control
    p_fdr = false_discovery_control(g.p_sim, method="bh")   # Benjamini-Hochberg across all units
    cls = np.where((p_fdr < 0.05) & (g.Zs > 0), "hot spot (p<0.05)",
                   np.where((p_fdr < 0.05) & (g.Zs < 0), "cold spot (p<0.05)", "not significant"))
    res.loc[vals.index, "gi_z"] = g.Zs
    res.loc[vals.index, "gi_p"] = g.p_sim
    res.loc[vals.index, "hotspot_class"] = cls
    return res


def run():
    for d in ["tables", "figures", "maps", "rasters"]:
        (C.OUT / d).mkdir(parents=True, exist_ok=True)
    C.DATA_PROC.mkdir(parents=True, exist_ok=True)

    pop, profile = IO.read_pop()
    units = U.load_units(profile)
    n = len(units)
    ids = features.rasterize(
        ((g, int(i)) for g, i in zip(units.geometry, units.unit_idx)),
        out_shape=pop.shape, transform=profile["transform"], fill=-1, dtype="int32",
    )
    inside = ids >= 0
    fid, fpop = ids[inside], pop[inside]
    print(f"{n} analysis units; {inside.sum()} grid cells; population inside units = {fpop.sum():,.0f}")

    xs, ys = G.cell_centers(profile["transform"], pop.shape)
    acc_green, acc_gb, green_area = G.compute(units, xs, ys)

    tot_pop = _bc(fid, fpop, n)
    unit_rows, city_rows, lst_by_year, ndvi_list = [], [], {}, []

    for year in C.YEARS:
        stack = IO.read_stack(year, profile)
        if stack is None:
            print(f"  {year}: file missing, skipped")
            continue
        lst, ndvi, nobs = stack
        valid = np.isfinite(lst) & np.isfinite(ndvi) & np.isfinite(nobs) & (nobs >= C.MIN_OBS) & inside
        lst_by_year[year] = np.where(valid, lst, np.nan)
        ndvi_list.append(np.where(valid, ndvi, np.nan))

        v, l, nd = valid[inside], lst[inside], ndvi[inside]
        vpop = np.where(v, fpop, 0.0)
        valid_pop = _bc(fid, vpop, n)
        vcells = _bc(fid, v.astype(float), n)
        cells = _bc(fid, np.ones_like(fpop), n)
        mean_lst = _div(_bc(fid, np.where(v, l, 0.0), n), vcells)
        popw_lst = _div(_bc(fid, np.where(v, l * fpop, 0.0), n), valid_pop)
        popw_ndvi = _div(_bc(fid, np.where(v, np.clip(nd, 0, None) * fpop, 0.0), n), valid_pop)
        reliable = (tot_pop > 0) & (_div(valid_pop, tot_pop) >= C.MIN_VALID_POP_SHARE)
        unit_rows.append(pd.DataFrame({
            "unit_idx": np.arange(n), "year": year, "mean_lst_c": mean_lst, "popw_lst_c": popw_lst,
            "popw_ndvi": popw_ndvi, "valid_cell_share": _div(vcells, cells),
            "valid_pop_share": _div(valid_pop, tot_pop), "reliable": reliable,
        }))

        m = valid & (pop > 0)
        lc, pc, nc = lst[m], pop[m], np.clip(ndvi[m], 0, None)
        base = M.weighted_quantile(lc, pc, 0.05)
        gap = M.quantile_group_gap(lc, pc, 0.2)
        db = M.double_burden(lc, pc, acc_green[m], 0.75)
        db_gb = M.double_burden(lc, pc, acc_gb[m], 0.75)
        city_rows.append({
            "year": year,
            "valid_pop_share_city": float(pc.sum() / fpop.sum()) if fpop.sum() else np.nan,
            "city_popw_lst_c": M.weighted_mean(lc, pc),
            "city_median_lst_c": M.weighted_quantile(lc, pc, 0.5),
            "coolest20_mean_lst_c": gap["low_mean"], "hottest20_mean_lst_c": gap["high_mean"],
            "heat_gap_hot20_minus_cool20_c": gap["gap"],
            "heat_excess_baseline_p05_c": base,
            "gini_heat_excess": M.weighted_gini(np.clip(lc - base, 0, None), pc),
            "ci_green_access_ranked_by_heat": M.concentration_index(acc_green[m].astype(float), pc, lc, ascending=False),
            "ci_green_blue_access_ranked_by_heat": M.concentration_index(acc_gb[m].astype(float), pc, lc, ascending=False),
            "ci_ndvi_ranked_by_heat": M.concentration_index(nc, pc, lc, ascending=False),
            "hot_quartile_threshold_c": db["threshold"],
            "share_pop_hot_quartile_no_green": db["share_city"],
            "share_of_hot_quartile_without_green": db["share_of_hot"],
            "share_pop_no_green_city": db["share_no_access_city"],
            "share_pop_hot_quartile_no_green_or_blue": db_gb["share_city"],
            "share_of_hot_quartile_without_green_or_blue": db_gb["share_of_hot"],
        })
        print(f"  {year}: processed (valid population share {city_rows[-1]['valid_pop_share_city']:.2f})")

    if not unit_rows:
        raise RuntimeError("No LST rasters found in data/raw/gee/. Run the GEE export first.")

    uy = pd.concat(unit_rows, ignore_index=True)
    city = pd.DataFrame(city_rows)
    uy.to_csv(C.OUT / "tables" / "unit_year_metrics.csv", index=False)
    city.to_csv(C.OUT / "tables" / "city_year_summary.csv", index=False)

    # ---- trends (absolute and relative to the city, which removes year-specific weather) ----
    uy["popw_rel"] = np.where(uy["reliable"], uy["popw_lst_c"], np.nan)
    wide = uy.pivot(index="unit_idx", columns="year", values="popw_rel")
    wide = wide.drop(columns=[y for y in C.EXCLUDE_YEARS if y in wide.columns])
    city_series = city.set_index("year")["city_popw_lst_c"].drop(index=list(C.EXCLUDE_YEARS), errors="ignore")
    rel = wide.sub(city_series, axis=1)
    years = np.array(sorted(wide.columns))
    trows = []
    for uidx in wide.index:
        ta = M.trend(years, wide.loc[uidx, years].to_numpy(), C.MIN_YEARS_FOR_TREND)
        tr = M.trend(years, rel.loc[uidx, years].to_numpy(), C.MIN_YEARS_FOR_TREND)
        trows.append({"unit_idx": uidx, "trend_c_per_yr": ta["slope"], "trend_p": ta["p_value"], "trend_n_years": ta["n_years"],
                      "rel_trend_c_per_yr": tr["slope"], "rel_trend_p": tr["p_value"]})
    trend_df = pd.DataFrame(trows)
    ctr = M.trend(years, city_series.reindex(years).to_numpy(), C.MIN_YEARS_FOR_TREND)
    pd.DataFrame([ctr]).to_csv(C.OUT / "tables" / "city_trend.csv", index=False)

    # ---- unit summary ----
    enough = wide.notna().sum(axis=1) >= C.MIN_YEARS_FOR_TREND
    mean_popw = wide.where(enough, np.nan).mean(axis=1)
    ndvi_wide = uy.assign(v=np.where(uy["reliable"], uy["popw_ndvi"], np.nan)).pivot(index="unit_idx", columns="year", values="v")
    summ = units.drop(columns="geometry").copy()
    summ["pop_total"] = tot_pop
    summ["mean_popw_lst_c"] = mean_popw.reindex(summ["unit_idx"]).to_numpy()
    summ["mean_popw_ndvi"] = ndvi_wide.where(enough, np.nan).mean(axis=1).reindex(summ["unit_idx"]).to_numpy()
    summ["green_access_share"] = _div(_bc(fid, fpop * acc_green[inside], n), tot_pop)
    summ["green_blue_access_share"] = _div(_bc(fid, fpop * acc_gb[inside], n), tot_pop)
    summ["green_area_m2_per_person"] = _div(green_area, tot_pop)
    summ = summ.merge(trend_df, on="unit_idx", how="left")
    hs = _hotspots(units, summ.set_index("unit_idx")["mean_popw_lst_c"])
    summ = summ.merge(hs.reset_index().rename(columns={"index": "unit_idx"}), on="unit_idx", how="left")

    ok = summ["mean_popw_lst_c"].notna() & (summ["pop_total"] > 0)
    heat_thr = M.weighted_quantile(summ.loc[ok, "mean_popw_lst_c"], summ.loc[ok, "pop_total"], 0.75)
    acc_thr = M.weighted_quantile(summ.loc[ok, "green_access_share"], summ.loc[ok, "pop_total"], 0.25)
    summ["priority_double_burden"] = ok & (summ["mean_popw_lst_c"] >= heat_thr) & (summ["green_access_share"] <= acc_thr)
    summ.to_csv(C.OUT / "tables" / "unit_summary.csv", index=False)
    units.merge(summ.drop(columns=["unit_id", "unit_name", "unit_type"]), on="unit_idx").to_file(
        C.DATA_PROC / "analysis_units.gpkg", layer="units", driver="GPKG")

    # ---- rasters and cell-level table ----
    p = profile.copy()
    p.update(count=1, dtype="float32", nodata=np.nan, compress="deflate")
    with np.errstate(all="ignore"):
        mean_lst_all = np.nanmean(np.stack(list(lst_by_year.values())), axis=0)
        mean_ndvi_all = np.nanmean(np.stack(ndvi_list), axis=0)
    for name, arr in [("mean_lst_c", mean_lst_all), ("mean_ndvi", mean_ndvi_all)]:
        with rasterio.open(C.OUT / "rasters" / f"{name}_{years.min()}_{years.max()}.tif", "w", **p) as dst:
            dst.write(arr.astype("float32"), 1)

    keep = inside & (pop > 0)
    cell = pd.DataFrame({"x": xs[keep], "y": ys[keep], "unit_idx": ids[keep], "pop": pop[keep],
                         "acc_green": acc_green[keep], "acc_green_blue": acc_gb[keep], "ndvi_mean": mean_ndvi_all[keep]})
    for y_, arr in lst_by_year.items():
        cell[f"lst_{y_}"] = arr[keep]
    cell.to_csv(C.DATA_PROC / "cell_level.csv.gz", index=False)
    print("Analysis complete. Tables in outputs/tables/, units in data/processed/analysis_units.gpkg")