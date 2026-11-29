"""Central configuration. Edit values here; every other module reads from this file."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROC = ROOT / "data" / "processed"
OUT = ROOT / "outputs"

# ---- Study period and season ------------------------------------------------
YEARS = list(range(2015, 2026))   # 2015-2025 inclusive
SEASON_START = 3                  # March
SEASON_END = 5                    # May (pre-monsoon hot season)

# ---- Study area -------------------------------------------------------------
# Approximate bounding box (west, south, east, north) around the Dhaka North and
# South City Corporation area. Verify it against your boundary file. When ward
# polygons (or a city boundary) are supplied, they decide which cells are analysed.
BBOX = (90.30, 23.66, 90.52, 23.92)
CRS_PROJ = "EPSG:32646"           # WGS 84 / UTM zone 46N (metres)
SCALE = 100                       # analysis grid resolution in metres (native Landsat thermal)

# ---- Google Earth Engine ----------------------------------------------------
GEE_PROJECT = "urbanheat-equity-bd"  # Google Cloud project id
DRIVE_FOLDER = "UrbanHeat_Equity_BD"
NODATA = -9999.0
POP_YEAR = 2020                   # WorldPop year (latest available in the GEE catalog; verify)
LST_VALID_RANGE_C = (15.0, 65.0)  # physical plausibility filter for surface temperature

# ---- Quality control --------------------------------------------------------
MIN_OBS = 2                       # minimum clear Landsat observations per pixel per season
MIN_VALID_POP_SHARE = 0.80        # unit-year is "reliable" if >= 80% of its population has valid LST
EXCLUDE_YEARS = ()                # sensitivity run: e.g. (2016, 2020) drops low-scene years from trends
MIN_YEARS_FOR_TREND = 8           # minimum reliable years for a unit-level trend

# ---- Green / blue access ----------------------------------------------------
ACCESS_DISTANCE_M = 400           # straight-line distance to a green or blue patch
MIN_PATCH_AREA_M2 = 1000          # ignore OSM patches smaller than 0.1 ha

# ---- Analysis units ---------------------------------------------------------
WARDS_FILE = DATA_RAW / "boundaries" / "dhaka_wards.geojson"
BOUNDARY_FILE = DATA_RAW / "boundaries" / "dhaka_city_boundary.geojson"
GRID_SIZE_M = 500                 # fallback square grid when no ward file is supplied
GISTAR_K = 8                      # nearest neighbours for Getis-Ord Gi*
GISTAR_PERMUTATIONS = 999
RANDOM_SEED = 42