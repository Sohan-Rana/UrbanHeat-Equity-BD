# Limitations and responsible interpretation

1. **Surface vs air temperature.** LST is the radiating temperature of surfaces at the satellite overpass (late morning). It correlates with, but is not, air temperature, night-time heat or heat stress.
2. **Resolution.** Landsat thermal bands are acquired at 100 m and distributed at 30 m; we analyse at 100 m. Small parks, narrow lanes and individual buildings are not resolved.
3. **Clouds, haze and composites.** Dhaka has persistent haze and increasing pre-monsoon cloud. Seasonal medians from few scenes (`N_OBS`) are noisier. Always report `valid_pop_share_city` and check the number of observations by year. In this run 2016 and 2020 had a mean of only 2.7 clear scenes per pixel (other years 4.9-16.0), so those two years are the least reliable; `EXCLUDE_YEARS` in `config.py` runs the trends without them.
4. **Sensor transition.** Landsat 9 joins in 2022. Landsat 8 and 9 are designed to be consistent, but small offsets cannot be excluded; the relative trend reduces, but does not remove, this risk.
5. **Population.** WorldPop is a modelled product, not a census count, and a single year (default 2020) is used for all heat years. Population shifts after that year are not captured.
6. **OpenStreetMap completeness.** Green space mapping in Dhaka may be incomplete, and mapping effort grows over time. The OSM snapshot is a single date applied to all years. Pop-weighted NDVI is provided to cross-check.
7. **Access definition.** Straight-line 400 m distance ignores barriers, gates, fees and street networks, and treats all green space as equally usable.
8. **No socioeconomic data.** Heat and green access are not income, vulnerability or health indicators. Do not describe results as impacts on poor or vulnerable groups unless you join real socioeconomic data, and cite it.
9. **Ecological inference.** Unit-level results describe areas, not individuals.
10. **Statistics.** Trend p-values are uncorrected for multiplicity and spatial autocorrelation (Gi* hot spots use Benjamini-Hochberg FDR correction across units); Gini of heat excess depends on its baseline; units with very small populations give unstable per-capita values.
11. **Boundary uncertainty.** Use official ward polygons with a stated source and date. The fallback grid is for exploration; in this run it covers the whole bounding box, not only the Dhaka city corporations.
12. **Causation.** This is a descriptive study; it does not show why heat differs.