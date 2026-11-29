"""Raster input helpers. All rasters must share the grid of the population raster."""
from __future__ import annotations

import numpy as np
import rasterio

from . import config as C


def lst_path(year: int):
    return C.DATA_RAW / "gee" / f"LST_NDVI_{year}.tif"


def pop_path():
    return C.DATA_RAW / "gee" / f"POP_{C.POP_YEAR}.tif"


def _clean(a):
    a = a.astype("float64")
    a[a <= C.NODATA + 1] = np.nan
    return a


def _check_alignment(src, profile, name):
    same_shape = (src.height, src.width) == (profile["height"], profile["width"])
    same_tf = np.allclose(tuple(src.transform)[:6], tuple(profile["transform"])[:6], atol=1e-6)
    if not (same_shape and same_tf):
        raise ValueError(f"{name} is not aligned with the population grid. Re-export all rasters with the same extent.")


def read_pop():
    path = pop_path()
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run the GEE export and download the GeoTIFFs into data/raw/gee/.")
    with rasterio.open(path) as src:
        pop = _clean(src.read(1))
        profile = src.profile.copy()
    pop = np.nan_to_num(pop, nan=0.0)
    pop[pop < 0] = 0.0
    return pop, profile


def read_stack(year: int, profile):
    """Return LST (deg C), NDVI and number of clear observations for one season."""
    path = lst_path(year)
    if not path.exists():
        return None
    with rasterio.open(path) as src:
        _check_alignment(src, profile, path.name)
        lst, ndvi, nobs = (_clean(src.read(i)) for i in (1, 2, 3))
    return lst, ndvi, nobs
