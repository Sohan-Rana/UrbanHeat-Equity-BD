"""Sanity check: compare satellite city LST with real Open-Meteo reanalysis air temperature."""
from __future__ import annotations

import pandas as pd
import requests
from scipy import stats

from . import config as C

URL = "https://archive-api.open-meteo.com/v1/archive"
DHAKA = (23.81, 90.41)


def run():
    city = pd.read_csv(C.OUT / "tables" / "city_year_summary.csv")
    rows = []
    for year in city["year"]:
        r = requests.get(URL, params={
            "latitude": DHAKA[0], "longitude": DHAKA[1],
            "start_date": f"{year}-{C.SEASON_START:02d}-01", "end_date": f"{year}-{C.SEASON_END:02d}-31",
            "daily": "temperature_2m_max", "timezone": "Asia/Dhaka"}, timeout=60)
        r.raise_for_status()
        tmax = pd.Series(r.json()["daily"]["temperature_2m_max"], dtype=float)
        rows.append({"year": int(year), "openmeteo_tmax_mean_c": tmax.mean()})
    df = city[["year", "city_popw_lst_c"]].merge(pd.DataFrame(rows), on="year")
    pr, pp = stats.pearsonr(df["city_popw_lst_c"], df["openmeteo_tmax_mean_c"])
    sr, sp = stats.spearmanr(df["city_popw_lst_c"], df["openmeteo_tmax_mean_c"])
    df.to_csv(C.OUT / "tables" / "validation_airtemp.csv", index=False)
    print(f"n={len(df)} years | Pearson r={pr:.2f} (p={pp:.3f}) | Spearman rho={sr:.2f} (p={sp:.3f})")
    print("Small sample and a different variable (air Tmax vs surface temperature at ~10:00 local time): treat as a plausibility check only.")
