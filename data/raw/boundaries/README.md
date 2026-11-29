# Boundary files (you supply these)

Place **one or both** files here (any CRS; they are reprojected automatically):

- `dhaka_wards.geojson`: ward polygons of the Dhaka North and South City Corporations. A name column called `ward_name`, `Ward`, `name` or similar is detected automatically.
- `dhaka_city_boundary.geojson`: a single outline used to clip the fallback grid when ward polygons are not available.

Use an official source (for example a national statistics office or a humanitarian data portal), and record the source, date and licence in `data/DATA_SOURCES.md`. Do not draw boundaries by hand or approximate them.

If neither file exists the pipeline runs on a 500 m grid over the bounding box in `urbanheat/config.py`, which is suitable for exploration but includes some area outside the city.
