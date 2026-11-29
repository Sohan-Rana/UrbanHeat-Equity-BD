"""Analysis units: official ward polygons when supplied, otherwise a regular grid."""
from __future__ import annotations

import geopandas as gpd
import numpy as np
from shapely.geometry import box

from . import config as C

NAME_CANDIDATES = ["ward_name", "WARD_NAME", "Ward_Name", "ward", "WARD", "Ward", "name", "NAME", "ADM4_EN", "adm4_en"]


def _union(gdf):
    return gdf.geometry.union_all() if hasattr(gdf.geometry, "union_all") else gdf.unary_union


def _grid(profile):
    t = profile["transform"]
    left, top = t.c, t.f
    right, bottom = left + profile["width"] * t.a, top + profile["height"] * t.e
    xs = np.arange(left, right, C.GRID_SIZE_M)
    ys = np.arange(bottom, top, C.GRID_SIZE_M)
    cells = [box(x, y, x + C.GRID_SIZE_M, y + C.GRID_SIZE_M) for x in xs for y in ys]
    gdf = gpd.GeoDataFrame(geometry=cells, crs=C.CRS_PROJ)
    if C.BOUNDARY_FILE.exists():
        boundary = gpd.read_file(C.BOUNDARY_FILE).to_crs(C.CRS_PROJ)
        gdf = gdf[gdf.centroid.within(_union(boundary))]
    gdf["unit_name"] = [f"grid_{i}" for i in range(len(gdf))]
    return gdf


def load_units(profile) -> gpd.GeoDataFrame:
    if C.WARDS_FILE.exists():
        gdf = gpd.read_file(C.WARDS_FILE).to_crs(C.CRS_PROJ)
        col = next((c for c in NAME_CANDIDATES if c in gdf.columns), None)
        gdf["unit_name"] = gdf[col].astype(str) if col else [f"ward_{i}" for i in range(len(gdf))]
        unit_type = "ward"
    else:
        print(f"No ward file at {C.WARDS_FILE}; using a {C.GRID_SIZE_M} m grid as analysis units.")
        gdf = _grid(profile)
        unit_type = "grid"
    gdf["geometry"] = gdf.geometry.make_valid()
    gdf = gdf[~gdf.geometry.is_empty].reset_index(drop=True)
    gdf["unit_idx"] = np.arange(len(gdf))
    gdf["unit_id"] = gdf["unit_idx"].map(lambda i: f"U{i:04d}")
    gdf["unit_type"] = unit_type
    return gdf[["unit_idx", "unit_id", "unit_name", "unit_type", "geometry"]]
