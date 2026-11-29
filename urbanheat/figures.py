"""Publication figures and maps built only from the computed tables and rasters."""
from __future__ import annotations

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import rasterio

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from . import config as C  # noqa: E402
from . import metrics as M  # noqa: E402


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print("saved", path.relative_to(C.ROOT))


def choropleth(gdf, col, title, fname, cmap="inferno", label="", categorical=False, colors=None):
    if categorical and colors:
        from matplotlib.colors import ListedColormap
        cmap = ListedColormap([colors[k] for k in sorted(gdf[col].dropna().unique())])
    fig, ax = plt.subplots(figsize=(7, 8))
    kw = {"loc": "lower left", "fontsize": 8} if categorical else {"label": label, "shrink": 0.6}
    gdf.plot(column=col, cmap=cmap, ax=ax, legend=True, categorical=categorical, linewidth=0.05, edgecolor="#888",
             missing_kwds={"color": "#dddddd"}, legend_kwds=kw)
    ax.set_title(title)
    ax.set_axis_off()
    _save(fig, C.OUT / "maps" / fname)


def raster_map(path, title, fname, cmap, label):
    with rasterio.open(path) as src:
        a = src.read(1, masked=True)
        b = src.bounds
    fig, ax = plt.subplots(figsize=(7, 8))
    im = ax.imshow(a, cmap=cmap, extent=(b.left, b.right, b.bottom, b.top))
    fig.colorbar(im, ax=ax, shrink=0.6, label=label)
    ax.set_title(title)
    ax.set_axis_off()
    _save(fig, C.OUT / "maps" / fname)


def make_all():
    tables = C.OUT / "tables"
    city = pd.read_csv(tables / "city_year_summary.csv")
    gdf = gpd.read_file(C.DATA_PROC / "analysis_units.gpkg", layer="units")
    y0, y1 = int(city["year"].min()), int(city["year"].max())

    for name, title, cmap, label in [("mean_lst_c", f"Mean pre-monsoon land surface temperature, {y0}-{y1}", "inferno", "deg C"),
                                    ("mean_ndvi", f"Mean NDVI, {y0}-{y1}", "YlGn", "NDVI")]:
        p = C.OUT / "rasters" / f"{name}_{y0}_{y1}.tif"
        if p.exists():
            raster_map(p, title, f"{name}.png", cmap, label)

    choropleth(gdf, "mean_popw_lst_c", "Population-weighted LST by unit (mean of reliable years)", "popw_lst_by_unit.png", "inferno", "deg C")
    choropleth(gdf, "green_access_share", f"Population within {C.ACCESS_DISTANCE_M} m of green space", "green_access_by_unit.png", "YlGn", "share")
    choropleth(gdf, "rel_trend_c_per_yr", "Heat trend relative to city mean (Theil-Sen)", "relative_trend_by_unit.png", "RdBu_r", "deg C / year")
    choropleth(gdf, "hotspot_class", "Getis-Ord Gi* heat hot spots", "hotspots.png", categorical=True,
               colors={"hot spot (p<0.05)": "#c0392b", "cold spot (p<0.05)": "#2c6fbb", "not significant": "#e6e6e6", "no reliable data": "#7f7f7f"})
    gdf["priority"] = gdf["priority_double_burden"].map({True: "hot + low green access", False: "other"})
    choropleth(gdf, "priority", "Double burden units (hottest quartile and lowest-access quartile)", "double_burden_units.png", categorical=True,
               colors={"hot + low green access": "#b30000", "other": "#e6e6e6"})

    # City series with Theil-Sen line
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(city["year"], city["city_popw_lst_c"], "o-", label="Population-weighted LST")
    t = M.trend(city["year"], city["city_popw_lst_c"], C.MIN_YEARS_FOR_TREND)
    if np.isfinite(t["slope"]):
        mid = np.nanmedian(city["city_popw_lst_c"])
        x = city["year"].to_numpy()
        ax.plot(x, mid + t["slope"] * (x - np.median(x)), "--", label=f"Theil-Sen {t['slope']:+.3f} C/yr (p={t['p_value']:.3f})")
    ax.set_xlabel("Year")
    ax.set_ylabel("deg C")
    ax.set_title("Citywide pre-monsoon heat exposure")
    ax.legend()
    _save(fig, C.OUT / "figures" / "city_trend.png")

    # Inequality through time
    fig, axs = plt.subplots(1, 2, figsize=(11, 4))
    axs[0].plot(city["year"], city["heat_gap_hot20_minus_cool20_c"], "o-")
    axs[0].set_title("Heat gap: hottest 20% minus coolest 20% of people")
    axs[0].set_ylabel("deg C")
    axs[1].plot(city["year"], city["ci_green_access_ranked_by_heat"], "o-", label="green access")
    axs[1].plot(city["year"], city["ci_ndvi_ranked_by_heat"], "s-", label="NDVI")
    axs[1].axhline(0, color="k", lw=0.6)
    axs[1].set_title("Concentration index (>0: benefit concentrated in cooler areas)")
    axs[1].legend()
    for a in axs:
        a.set_xlabel("Year")
    _save(fig, C.OUT / "figures" / "inequality_through_time.png")

    # Lorenz and concentration curves from the cell-level table
    cells = pd.read_csv(C.DATA_PROC / "cell_level.csv.gz")
    lcols = sorted(c for c in cells.columns if c.startswith("lst_"))
    if lcols:
        fig, axs = plt.subplots(1, 2, figsize=(11, 5))
        for col in (lcols[0], lcols[-1]):
            d = cells[["pop", col, "acc_green"]].dropna()
            base = M.weighted_quantile(d[col], d["pop"], 0.05)
            p, L = M.lorenz_curve(np.clip(d[col] - base, 0, None), d["pop"])
            axs[0].plot(p, L, label=col.replace("lst_", ""))
            p2, c2 = M.concentration_curve(d["acc_green"].astype(float), d["pop"], d[col], ascending=False)
            axs[1].plot(p2, c2, label=col.replace("lst_", ""))
        for a in axs:
            a.plot([0, 1], [0, 1], "k--", lw=0.7)
            a.legend()
        axs[0].set_title("Lorenz curve of heat excess (population-weighted)")
        axs[0].set_xlabel("Cumulative population share (coolest first)")
        axs[0].set_ylabel("Cumulative heat excess share")
        axs[1].set_title("Concentration curve of green access (hottest first)")
        axs[1].set_xlabel("Cumulative population share (hottest first)")
        axs[1].set_ylabel("Cumulative share of people with green access")
        _save(fig, C.OUT / "figures" / "lorenz_and_concentration.png")
