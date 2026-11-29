# Methodology

## 1. Study area and grid
Dhaka city (North and South City Corporations). All rasters share one grid: EPSG:32646 (UTM 46N), 100 m cells, aligned to multiples of 100 m. The bounding box in `urbanheat/config.py` is approximate; ward polygons (or a boundary file) decide which cells enter the analysis.

## 2. Land surface temperature and NDVI
- Collections: `LANDSAT/LC08/C02/T1_L2` (2015-2025) and `LANDSAT/LC09/C02/T1_L2` (2022-2025).
- LST (deg C) = `ST_B10 x 0.00341802 + 149.0 - 273.15` (USGS Collection 2 Level 2 scaling).
- NDVI = (NIR - Red) / (NIR + Red) from `SR_B5` and `SR_B4`, scaled by `0.0000275 - 0.2`.
- Masking: `QA_PIXEL` bits 0-4 (fill, dilated cloud, cirrus, cloud, cloud shadow). LST outside 15-65 deg C is discarded as physically implausible.
- Season: March-May each year (hot pre-monsoon season, before the monsoon cloud cover dominates). One median composite per year.
- Resampling to 100 m by mean (`reduceResolution`) matches the native thermal sensor resolution. `N_OBS` records the number of clear observations; pixels with `N_OBS < MIN_OBS` (default 2) are excluded.

## 3. Population
WorldPop Global Project 100 m counts (`WorldPop/GP/100m/pop`, country BGD). Counts are converted to density with the true pixel area, bilinearly resampled to the analysis grid, and converted back to counts per 100 m cell, which approximately conserves totals. `python -m urbanheat.cli gee-check-pop` prints the total before and after regridding so you can verify it. The year defaults to 2020 (the latest in the catalog at the time of writing; verify in the catalog) and is held fixed for all heat years.

## 4. Analysis units
Ward polygons if `data/raw/boundaries/dhaka_wards.geojson` exists; otherwise a regular 500 m grid (optionally clipped by `dhaka_city_boundary.geojson`). A cell belongs to the unit that contains its centre.

A **unit-year is reliable** if at least 80% of its population lives in cells with valid LST. Only reliable unit-years enter trends, hot spot analysis and rankings.

## 5. Exposure metrics
For unit *u* and year *t* with cells *i* (population *p_i*, valid LST *L_i*):

- Population-weighted LST: `PW_u,t = sum(p_i L_i) / sum(p_i)`.
- City exposure: the same sum over all valid cells in the city.

## 6. Green and blue accessibility
Green patches: OSM `leisure` = park, garden, playground, recreation_ground, nature_reserve; `landuse` = forest, grass, meadow, village_green, recreation_ground; `natural` = wood, scrub, grassland, wetland. Blue: `natural=water`, `waterway=riverbank`, `landuse` = reservoir, basin. Patches under 1,000 m2 are ignored.

A cell has access if its centre lies within 400 m (straight line) of a patch. Reported per unit: share of population with green access, share with green-or-blue access, green area per person, and population-weighted NDVI (independent of OSM completeness).

## 7. Inequality metrics (person level, 100 m cells)
All use population weights.

- **Heat gap**: mean LST of the hottest 20% of people minus the coolest 20%.
- **Gini of heat excess**: Gini coefficient (trapezoid Lorenz formula) of `max(L_i - P05, 0)`, where `P05` is the weighted 5th percentile LST that year. Temperature in degrees Celsius has an arbitrary zero, so the Gini of raw LST would be meaningless; the baseline makes the index interpretable but baseline-dependent. Prefer the heat gap and concentration indices for comparisons.
- **Concentration index** `C = 2 cov(h, r) / mean(h)` where `h` is green access (0/1) or NDVI and `r` is the fractional population rank when people are ordered from **hottest to coolest**. `C > 0` means the resource is concentrated among cooler populations (an inequity against hot areas); `C < 0` the opposite; `0` means no association with heat.
- **Double burden**: share of the city population in the hottest quartile (weighted P75 of LST) and without green access; also reported as a share of the hottest-quartile population.

## 8. Trends
For each unit: the Theil-Sen slope and the Mann-Kendall test (Kendall's tau between year and value) on reliable years, with at least 8 years. The **relative trend** subtracts the city value each year first, removing year-to-year weather and composite differences, so it shows whether a unit is warming faster or slower than the rest of the city. p-values are not corrected for multiple testing or spatial autocorrelation; treat them as screening evidence.

## 9. Hot spots and priority units
Getis-Ord Gi* (esda) on each reliable unit's multi-year mean pop-weighted LST, row-standardised 8-nearest-neighbour weights on centroids, 999 conditional permutations, seed 42. Hot/cold spot = pseudo p < 0.05 with the sign of Gi*.

Priority (double burden) units: mean PW-LST in the population-weighted top quartile and green access share in the bottom quartile of reliable units.

## 10. Validation
`python -m urbanheat.cli validate` compares annual city LST with the mean March-May daily maximum air temperature from the Open-Meteo archive. This is a plausibility check on a different variable with about 11 points, not a calibration.

## 11. Reproducibility
The pipeline is deterministic given the downloaded rasters and OSM snapshot (the OSM download date is stored in `data/raw/osm/osm_metadata.json`). Fixed random seed for permutations. Unit tests cover all statistical functions.
