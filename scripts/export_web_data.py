"""Create a light GeoJSON for the web app from the real analysis output.

Run from the repo root after `python -m urbanheat.cli all-local`:
    python scripts/export_web_data.py
"""
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed" / "analysis_units.gpkg"
OUT = ROOT / "outputs" / "web"

KEEP = [
    "unit_idx", "unit_name", "pop_total", "mean_popw_lst_c", "mean_popw_ndvi",
    "green_access_share", "green_blue_access_share", "green_area_m2_per_person",
    "trend_c_per_yr", "trend_p", "rel_trend_c_per_yr", "rel_trend_p",
    "hotspot_class", "priority_double_burden",
]

gdf = gpd.read_file(SRC, layer="units").to_crs(4326)
cols = [c for c in KEEP if c in gdf.columns]
gdf = gdf[cols + ["geometry"]].copy()
gdf["geometry"] = gdf.geometry.simplify(0.00005, preserve_topology=True)
for c in cols:
    if pd.api.types.is_float_dtype(gdf[c]):
        gdf[c] = gdf[c].round(4)
OUT.mkdir(parents=True, exist_ok=True)
gdf.to_file(OUT / "units.geojson", driver="GeoJSON")
print(f"Wrote {OUT / 'units.geojson'} ({len(gdf)} units, {(OUT / 'units.geojson').stat().st_size / 1e6:.1f} MB)")
