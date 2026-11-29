# UrbanHeat-Equity-BD

**Satellite-based assessment of population-weighted urban heat exposure and green cooling accessibility inequality in Dhaka, Bangladesh (2015-2025).**

[![tests](https://github.com/Sohan-Rana/UrbanHeat-Equity-BD/actions/workflows/tests.yml/badge.svg)](https://github.com/Sohan-Rana/UrbanHeat-Equity-BD/actions)
![license](https://img.shields.io/badge/license-MIT-blue)
![data](https://img.shields.io/badge/data-real%20only-green)
**[🔴 Live demo: interactive maps and charts](https://urbanheat-equity-bd-8kj3lwjlmfjbbvzmx8ezhf.streamlit.app/)**
> **Real data only.** Every number, map and figure produced by this repository comes from public satellite, population and OpenStreetMap data. There is no simulated, filled-in or placeholder data. The only synthetic arrays in the repo are the tiny hand-checkable inputs in `tests/`, which test the code, not the study.

---

## 1. Why this project

Heat is not felt equally. In a dense, fast-growing megacity such as Dhaka, some neighbourhoods have large populations, hot surfaces and little vegetation or water nearby, while others are cooler and greener. Averaging temperature over the city hides this. This project asks **who** is exposed to the most heat and **who** has the least access to cooling green and blue space.

## 2. Research questions

1. How did pre-monsoon land surface temperature (LST) change across Dhaka from 2015 to 2025?
2. How is heat exposure distributed across the population (not across area)?
3. Is access to green and blue space lower where people are exposed to more heat (a heat-green inequity)?
4. Which wards or grid cells are statistically significant heat hot spots and which carry a **double burden** (high heat and low green access)?
5. Is the inequality getting larger or smaller over time?

## 3. Data (all real, all open)

| Layer | Source | Use |
|---|---|---|
| Land surface temperature, NDVI | Landsat 8 (2015-2025) and Landsat 9 (2022-2025), Collection 2 Level 2, via Google Earth Engine | Seasonal heat and vegetation |
| Population | WorldPop Global Project 100 m counts | Population weighting |
| Parks, gardens, forests, water | OpenStreetMap via OSMnx | Green/blue accessibility |
| Ward boundaries (optional) | User-supplied official boundaries | Analysis units |
| Air temperature (check only) | Open-Meteo historical archive | Plausibility check |

Full provenance, licences and citation text: [`data/DATA_SOURCES.md`](data/DATA_SOURCES.md).

## 4. Method in brief

1. **Seasonal composites.** For each year, cloud-masked Landsat scenes from March to May are reduced to a per-pixel median LST (deg C) and NDVI on a common 100 m UTM 46N grid. Pixels need at least 2 clear observations.
2. **Population-weighted exposure.** For each unit, `sum(LST x population) / sum(population)` over valid cells.
3. **Green and blue access.** Share of a unit's population whose 100 m cell centre lies within 400 m of an OSM green patch (and, separately, green or blue). Green area per person is also reported. Pop-weighted NDVI is a second indicator that does not depend on OSM completeness.
4. **Inequality metrics (person-level, 100 m cells).**
   - *Heat gap:* mean LST of the hottest 20% of people minus the coolest 20%.
   - *Gini of heat excess* above the 5th population-weighted percentile.
   - *Concentration index* of green access and NDVI with people ranked from hottest to coolest. Positive values mean cooling resources are concentrated in cooler areas.
   - *Double burden share:* people in the hottest quartile who lack green access.
5. **Trends.** Theil-Sen slope with a Mann-Kendall (Kendall tau) test, for each unit, both absolute and relative to the city mean (which removes year-specific weather).
6. **Hot spots.** Getis-Ord Gi* with 8 nearest-neighbour weights and 999 permutations; Benjamini-Hochberg FDR correction (q < 0.05) is applied across all units.
7. **Priority units.** Hottest population-weighted quartile and zero green access (more than a quarter of the population has no green space within 400 m, so the lowest-access quartile is exactly zero access).

Equations and design choices: [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md). Read [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md) before interpreting any result.

## 5. Repository layout

```
UrbanHeat-Equity-BD/
├── README.md  LICENSE  CITATION.cff  requirements.txt  pyproject.toml
├── .github/workflows/tests.yml      # unit tests on every push
├── data/
│   ├── DATA_SOURCES.md              # provenance and licences
│   ├── raw/gee/                     # Landsat composites + WorldPop GeoTIFFs (from Earth Engine)
│   ├── raw/osm/                     # OSM green/blue polygons (downloaded)
│   ├── raw/boundaries/              # ward boundaries (you supply; see its README)
│   └── processed/                   # analysis_units.gpkg, cell_level.csv.gz
├── urbanheat/                       # the pipeline (config, GEE export, OSM, analysis, figures)
├── tests/test_metrics.py            # unit tests for the statistics
├── notebooks/01_explore_results.ipynb
├── docs/                            # METHODOLOGY.md, LIMITATIONS.md
└── outputs/                         # tables/, figures/, maps/, rasters/
```

## 6. How to reproduce

```bash
# 1. Environment
git clone https://github.com/Sohan-Rana/UrbanHeat-Equity-BD.git
cd UrbanHeat-Equity-BD
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Earth Engine (free for non-commercial use; needs a Google Cloud project)
earthengine authenticate
#    then set GEE_PROJECT in urbanheat/config.py

# 3. Export real satellite + population rasters to your Google Drive
python -m urbanheat.cli gee-export
python -m urbanheat.cli gee-check-pop     # optional: population totals before vs after regridding
#    When tasks finish (https://code.earthengine.google.com/tasks), download all
#    GeoTIFFs from Drive folder "UrbanHeat_Equity_BD" into data/raw/gee/

# 4. Download real OpenStreetMap green and blue polygons
python -m urbanheat.cli osm

# 5. (Recommended) add official ward polygons, see data/raw/boundaries/README.md
#    Without them the pipeline uses a 500 m grid as analysis units.

# 6. Run the analysis and make figures
python -m urbanheat.cli all-local

# 7. Optional plausibility check against Open-Meteo air temperature
python -m urbanheat.cli validate

# Tests
pip install pytest && pytest -q
```

## 7. Outputs

| File | Content |
|---|---|
| `outputs/tables/city_year_summary.csv` | Per year: city exposure, heat gap, Gini, concentration indices, double-burden shares |
| `outputs/tables/unit_year_metrics.csv` | Per unit and year: LST, NDVI, coverage and reliability flags |
| `outputs/tables/unit_summary.csv` | Per unit: mean exposure, green access, trends, Gi* class, priority flag |
| `outputs/tables/city_trend.csv` | Citywide Theil-Sen trend and p-value |
| `outputs/maps/*.png`, `outputs/figures/*.png` | Maps, trend, Lorenz and concentration curves |
| `outputs/rasters/*.tif` | Multi-year mean LST and NDVI rasters |
| `data/processed/analysis_units.gpkg` | Units with all metrics, ready for GIS |

## 8. Results

Run on the real data (Landsat pre-monsoon LST 2015-2025, WorldPop 2020, OSM) using the **500 m grid fallback**: no ward file was supplied, so the study area is the whole bounding box (about 15.66 million people), not the Dhaka city corporations only. Treat all figures as exploratory until re-run with ward polygons.

| Result | Value |
|---|---|
| Analysis units | 2,773 grid cells (2,709 with reliable data) |
| Data coverage (`valid_pop_share_city`) | 0.88-1.00 per year; 2016 = 0.91 and 2020 = 0.88 are the weakest |
| Clear Landsat scenes per pixel | mean 2.7 in 2016 and 2020 versus 4.9-16.0 in other years |
| City population-weighted LST, season mean | 30.9 C (2017) to 40.0 C (2015) |
| City trend 2015-2025 (Theil-Sen) | +0.14 C/yr, 95% CI -0.53 to +0.81, p = 0.76: no detectable trend |
| Same trend without 2016 and 2020 | +0.03 C/yr, p = 1.0 (9 years): still no trend |
| Gi* hot spots / cold spots (FDR < 0.05) | 560 (20%) / 605 (22%) units |
| Population within 400 m of green space | about 51% (about 49% have none) |
| Concentration index, green access ranked by heat | -0.06 to +0.05 across years, about 0: no consistent link |
| Double-burden units (hot and zero green access) | 206 units, about 1.36 million people (8.7%) |

**Interpretation.**
- Year-to-year swings in city mean LST (31-40 C) are large. 2016 and 2020 rest on very few clear scenes, so those two years are least reliable. The trend is statistically indistinguishable from zero with or without them.
- Heat is spatially clustered: hot spots form contiguous blocks in the dense centre, cold spots sit at the periphery and along water or vegetation.
- Green access is not systematically worse in hotter cells (concentration index near zero), but a sizeable group of cells combines high heat with no green access (`outputs/maps/double_burden_units.png`).
- The Open-Meteo air-temperature check (`validate`) has not been run yet.

![Hot spots](outputs/maps/hotspots.png)
![Double burden units](outputs/maps/double_burden_units.png)

## 9. Limitations (short version)

- Surface temperature at about 10 a.m. local time is not air temperature or human heat stress.
- Landsat thermal data are 100 m natively; cloud, haze and the monsoon limit usable scenes.
- Population is a single WorldPop year (2020 by default) held fixed across 2015-2025.
- OSM completeness varies; access uses straight-line distance, not walking routes.
- Heat and green access are not income or vulnerability measures. Findings describe exposure, not health outcomes.

Details: [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md).

## 10. Citation

See [`CITATION.cff`](CITATION.cff). Please also cite the underlying datasets listed in `data/DATA_SOURCES.md`.

## 11. Licence

Code: MIT (see `LICENSE`). Data keep their original licences (Landsat: USGS public domain policy; WorldPop: CC BY 4.0; OpenStreetMap: ODbL; check any boundary file you add).
