# Data sources and provenance

Access dates are the dates the data were retrieved for the run reported in the README.

| Dataset | Provider / ID | Used for | Licence (verify on source page) | Access date |
|---|---|---|---|---|
| Landsat 8 OLI/TIRS Collection 2 Level 2 | USGS; Earth Engine `LANDSAT/LC08/C02/T1_L2` | LST, NDVI 2015-2025 | USGS public domain policy; credit USGS | 2026-11-29 |
| Landsat 9 OLI-2/TIRS-2 Collection 2 Level 2 | USGS; Earth Engine `LANDSAT/LC09/C02/T1_L2` | LST, NDVI 2022-2025 | USGS public domain policy; credit USGS | 2026-11-29 |
| WorldPop Global Project 100 m population | WorldPop, University of Southampton; Earth Engine `WorldPop/GP/100m/pop` (country BGD, year in `config.POP_YEAR`) | Population weights | CC BY 4.0 | 2026-11-29 |
| OpenStreetMap features | OpenStreetMap contributors, via OSMnx | Green and blue space polygons | ODbL 1.0, (c) OpenStreetMap contributors | 2026-11-29 (see `data/raw/osm/osm_metadata.json`) |
| Ward boundaries | Not used in this run (500 m grid fallback). Supply an official source to replace the grid. | Analysis units | Check the dataset's licence | not used |
| Open-Meteo Historical Weather API | open-meteo.com | Plausibility check | CC BY 4.0 data; check API terms for your use | not yet run |

## Notes
- Google Earth Engine is free for eligible non-commercial use; follow its terms when publishing.
- `WorldPop/GP/100m/pop` is deprecated (superseded by `WorldPop/GP/100m/R2025A/v1/pop`). The deprecated asset was used for this run and still worked at export time.
- Catalog ids and available years change over time. Before publishing, confirm each id and year range on the Earth Engine Data Catalog and record the version in this file.
- Suggested citations: Landsat (USGS Landsat Collection 2 Level 2 Science Products); WorldPop (www.worldpop.org); OpenStreetMap contributors (openstreetmap.org/copyright); Open-Meteo (open-meteo.com).