"""Export real satellite and population rasters from Google Earth Engine to Google Drive.

Products
--------
* Landsat 8 (2015-2025) and Landsat 9 (2022-2025) Collection 2 Level 2:
  ST_B10 (surface temperature), SR_B4/SR_B5 (red / near infrared) and QA_PIXEL.
* WorldPop Global Project 100 m population counts (GEE catalog id WorldPop/GP/100m/pop).

All exports share one grid: EPSG:32646, 100 m, aligned to multiples of 100 m.
Run `earthengine authenticate` once before using this module.
"""
from __future__ import annotations

import math

import ee
from pyproj import Transformer

from . import config as C


def _init():
    ee.Initialize(project=C.GEE_PROJECT) if C.GEE_PROJECT else ee.Initialize()


def grid_extent():
    """Projected extent (x0, y0, x1, y1) snapped outward to the 100 m grid."""
    tr = Transformer.from_crs("EPSG:4326", C.CRS_PROJ, always_xy=True)
    w, s, e, n = C.BBOX
    pts = [tr.transform(x, y) for x, y in [(w, s), (w, n), (e, s), (e, n)]]
    xs, ys = zip(*pts)
    x0 = math.floor(min(xs) / C.SCALE) * C.SCALE
    x1 = math.ceil(max(xs) / C.SCALE) * C.SCALE
    y0 = math.floor(min(ys) / C.SCALE) * C.SCALE
    y1 = math.ceil(max(ys) / C.SCALE) * C.SCALE
    return x0, y0, x1, y1


def _mask_and_convert(img):
    qa = img.select("QA_PIXEL")
    # Collection 2 QA_PIXEL bits: 0 fill, 1 dilated cloud, 2 cirrus, 3 cloud, 4 cloud shadow
    clear = (
        qa.bitwiseAnd(1 << 0).eq(0)
        .And(qa.bitwiseAnd(1 << 1).eq(0))
        .And(qa.bitwiseAnd(1 << 2).eq(0))
        .And(qa.bitwiseAnd(1 << 3).eq(0))
        .And(qa.bitwiseAnd(1 << 4).eq(0))
    )
    lst = img.select("ST_B10").multiply(0.00341802).add(149.0).subtract(273.15).rename("LST_C")
    refl = img.select(["SR_B4", "SR_B5"]).multiply(0.0000275).add(-0.2)
    ndvi = refl.normalizedDifference(["SR_B5", "SR_B4"]).rename("NDVI")
    lo, hi = C.LST_VALID_RANGE_C
    plausible = lst.gt(lo).And(lst.lt(hi))
    out = ee.Image.cat([lst, ndvi]).updateMask(clear.And(plausible))
    return out.copyProperties(img, ["system:time_start"])


def seasonal_composite(year: int):
    region = ee.Geometry.Rectangle(list(C.BBOX))
    start = ee.Date.fromYMD(year, C.SEASON_START, 1)
    end = ee.Date.fromYMD(year, C.SEASON_END, 1).advance(1, "month")
    col = ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
    if year >= 2022:  # Landsat 9 imagery is available from late 2021
        col = col.merge(ee.ImageCollection("LANDSAT/LC09/C02/T1_L2"))
    col = col.filterBounds(region).filterDate(start, end).map(_mask_and_convert)

    proj = ee.Image(col.first()).select("LST_C").projection()
    n_obs = col.select("LST_C").count().rename("N_OBS")
    comp = col.select(["LST_C", "NDVI"]).median().addBands(n_obs).setDefaultProjection(proj)
    comp = comp.reduceResolution(reducer=ee.Reducer.mean(), bestEffort=True, maxPixels=1024)
    comp = comp.reproject(crs=C.CRS_PROJ, scale=C.SCALE)
    return comp.unmask(C.NODATA)


def population_image():
    """WorldPop counts re-gridded to the analysis grid, conserving density."""
    pop = (
        ee.ImageCollection("WorldPop/GP/100m/pop")
        .filter(ee.Filter.eq("country", "BGD"))
        .filter(ee.Filter.eq("year", C.POP_YEAR))
        .first()
        .select("population")
    )
    native = pop.projection()
    area = ee.Image.pixelArea().reproject(native)           # true pixel area in m2
    dens = pop.divide(area).reproject(native)               # people per m2
    out = dens.resample("bilinear").reproject(crs=C.CRS_PROJ, scale=C.SCALE)
    return out.multiply(C.SCALE * C.SCALE).rename("POP").unmask(0)


def _export(image, name: str):
    x0, y0, x1, y1 = grid_extent()
    region = ee.Geometry.Rectangle([x0, y0, x1, y1], proj=C.CRS_PROJ, geodesic=False)
    task = ee.batch.Export.image.toDrive(
        image=image.toFloat(),
        description=name,
        folder=C.DRIVE_FOLDER,
        fileNamePrefix=name,
        region=region,
        crs=C.CRS_PROJ,
        crsTransform=[C.SCALE, 0, x0, 0, -C.SCALE, y1],
        maxPixels=int(1e9),
        fileFormat="GeoTIFF",
    )
    task.start()
    print(f"Started export: {name}")


def export_all():
    _init()
    for year in C.YEARS:
        _export(seasonal_composite(year), f"LST_NDVI_{year}")
    _export(population_image(), f"POP_{C.POP_YEAR}")
    print(
        f"Exports queued to Google Drive folder '{C.DRIVE_FOLDER}'. Track them at https://code.earthengine.google.com/tasks\n"
        "When finished, download the GeoTIFFs into data/raw/gee/."
    )


def check_population():
    """Print total population in the study extent: native WorldPop vs the re-gridded export."""
    _init()
    x0, y0, x1, y1 = grid_extent()
    region = ee.Geometry.Rectangle([x0, y0, x1, y1], proj=C.CRS_PROJ, geodesic=False)
    native = (
        ee.ImageCollection("WorldPop/GP/100m/pop")
        .filter(ee.Filter.eq("country", "BGD"))
        .filter(ee.Filter.eq("year", C.POP_YEAR))
        .first()
        .select("population")
    )
    a = native.reduceRegion(ee.Reducer.sum(), region, scale=native.projection().nominalScale(), maxPixels=int(1e10))
    b = population_image().reduceRegion(ee.Reducer.sum(), region, scale=C.SCALE, crs=C.CRS_PROJ, maxPixels=int(1e10))
    print("Native WorldPop total :", a.getInfo())
    print("Re-gridded total      :", b.getInfo())
