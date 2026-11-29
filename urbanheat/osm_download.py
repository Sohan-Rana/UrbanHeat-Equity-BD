"""Download real green and blue space polygons from OpenStreetMap (ODbL) with OSMnx (>= 2.0)."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import geopandas as gpd
import osmnx as ox

from . import config as C

GREEN_TAGS = {
    "leisure": ["park", "garden", "playground", "recreation_ground", "nature_reserve"],
    "landuse": ["forest", "grass", "meadow", "village_green", "recreation_ground"],
    "natural": ["wood", "scrub", "grassland", "wetland"],
}
BLUE_TAGS = {
    "natural": ["water"],
    "waterway": ["riverbank"],
    "landuse": ["reservoir", "basin"],
}
KEEP_COLS = ["leisure", "landuse", "natural", "waterway", "name"]


def _fetch(tags):
    w, s, e, n = C.BBOX
    gdf = ox.features_from_bbox(bbox=(w, s, e, n), tags=tags)
    gdf = gdf[gdf.geometry.geom_type.isin(["Polygon", "MultiPolygon"])].reset_index()
    cols = [c for c in KEEP_COLS if c in gdf.columns] + ["geometry"]
    gdf = gdf[cols].copy()
    for c in cols[:-1]:
        gdf[c] = gdf[c].astype(str)
    return gpd.GeoDataFrame(gdf, geometry="geometry", crs="EPSG:4326")


def download():
    out = C.DATA_RAW / "osm"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "osm_features.gpkg"
    if path.exists():
        path.unlink()
    meta = {"downloaded_utc": datetime.now(timezone.utc).isoformat(), "bbox_w_s_e_n": C.BBOX,
            "osmnx_version": ox.__version__, "license": "ODbL 1.0, (c) OpenStreetMap contributors"}
    for layer, tags in [("green", GREEN_TAGS), ("blue", BLUE_TAGS)]:
        gdf = _fetch(tags)
        gdf.to_file(path, layer=layer, driver="GPKG")
        meta[f"n_{layer}_polygons"] = int(len(gdf))
        print(f"{layer}: {len(gdf)} polygons")
    (out / "osm_metadata.json").write_text(json.dumps(meta, indent=2))
    print(f"Saved {path}")
