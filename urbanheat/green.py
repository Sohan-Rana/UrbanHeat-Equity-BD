"""Green and blue cooling-space accessibility from real OpenStreetMap polygons."""
from __future__ import annotations

import geopandas as gpd
import numpy as np
import shapely

from . import config as C


def cell_centers(transform, shape):
    rows, cols = np.indices(shape)
    xs = transform.c + (cols + 0.5) * transform.a
    ys = transform.f + (rows + 0.5) * transform.e
    return xs, ys


def _load(layer):
    path = C.DATA_RAW / "osm" / "osm_features.gpkg"
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run: python -m urbanheat.cli osm")
    gdf = gpd.read_file(path, layer=layer).to_crs(C.CRS_PROJ)
    gdf["geometry"] = gdf.geometry.make_valid()
    return gdf[gdf.geometry.area >= C.MIN_PATCH_AREA_M2]


def _union(gdf):
    if gdf.empty:
        return None
    return gdf.geometry.union_all() if hasattr(gdf.geometry, "union_all") else gdf.unary_union


def _access(union_geom, xs, ys):
    if union_geom is None:
        return np.zeros(xs.shape, dtype=bool)
    buf = union_geom.buffer(C.ACCESS_DISTANCE_M)
    shapely.prepare(buf)
    return shapely.contains_xy(buf, xs.ravel(), ys.ravel()).reshape(xs.shape)


def _area_by_unit(units, union_geom):
    if union_geom is None:
        return np.zeros(len(units))
    g = gpd.GeoDataFrame(geometry=[union_geom], crs=C.CRS_PROJ)
    inter = gpd.overlay(units[["unit_idx", "geometry"]], g, how="intersection", keep_geom_type=True)
    inter["a"] = inter.geometry.area
    s = inter.groupby("unit_idx")["a"].sum()
    return s.reindex(units["unit_idx"]).fillna(0.0).to_numpy()


def compute(units, xs, ys):
    """Return boolean access grids (green; green or blue) and green area (m2) per unit."""
    green, blue = _load("green"), _load("blue")
    g_union, b_union = _union(green), _union(blue)
    acc_green = _access(g_union, xs, ys)
    acc_blue = _access(b_union, xs, ys)
    return acc_green, acc_green | acc_blue, _area_by_unit(units, g_union)
