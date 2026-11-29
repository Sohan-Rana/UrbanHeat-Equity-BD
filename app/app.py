"""UrbanHeat-Equity-BD: interactive viewer for the real analysis results.

The app only reads files already produced by the pipeline (no Earth Engine, no downloads):
  outputs/web/units.geojson            <- python scripts/export_web_data.py
  outputs/tables/city_year_summary.csv
  outputs/tables/city_trend.csv        (optional)
"""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


def find_root():
    here = Path(__file__).resolve()
    for p in [here.parent, *here.parents]:
        if (p / "outputs" / "tables").exists():
            return p
    return here.parents[1]


ROOT = find_root()
UNITS = ROOT / "outputs" / "web" / "units.geojson"
CITY = ROOT / "outputs" / "tables" / "city_year_summary.csv"
TREND = ROOT / "outputs" / "tables" / "city_trend.csv"

st.set_page_config(page_title="UrbanHeat-Equity-BD", page_icon="🌡️", layout="wide")

LAYERS = {
    "Population-weighted land surface temperature (deg C)": ("mean_popw_lst_c", "inferno", "deg C"),
    "Population within 400 m of green space (share)": ("green_access_share", "YlGn", "share"),
    "Population within 400 m of green or blue space (share)": ("green_blue_access_share", "YlGn", "share"),
    "Population-weighted NDVI": ("mean_popw_ndvi", "YlGn", "NDVI"),
    "Heat trend relative to city (deg C / year)": ("rel_trend_c_per_yr", "RdBu_r", "deg C/yr"),
    "Getis-Ord Gi* hot / cold spots": ("hotspot_class", None, ""),
    "Double burden units (hot and low green access)": ("priority_label", None, ""),
}


@st.cache_data(show_spinner=False)
def load_units():
    gj = json.loads(UNITS.read_text())
    df = pd.DataFrame([f["properties"] for f in gj["features"]])
    return gj, df


@st.cache_data(show_spinner=False)
def load_csv(path):
    return pd.read_csv(path) if Path(path).exists() else None


def color_map(values):
    out = {}
    for v in values:
        s = str(v).lower()
        out[v] = "#d73027" if "hot" in s else "#4575b4" if "cold" in s else "#cccccc"
    return out


missing = [p for p in (UNITS, CITY) if not p.exists()]
if missing:
    st.error("Missing files:\n\n" + "\n".join(f"- `{p}`" for p in missing)
             + "\n\nRun `python scripts/export_web_data.py` and commit `outputs/`.")
    st.stop()

geojson, units = load_units()
city = load_csv(CITY)
trend = load_csv(TREND)
units["pop_total"] = units["pop_total"].fillna(0)
if "priority_double_burden" in units.columns:
    units["priority_label"] = units["priority_double_burden"].map(
        {True: "hot + low green access", False: "other"}).fillna("no reliable data")

st.title("🌡️ UrbanHeat-Equity-BD")
st.caption("Satellite-based assessment of population-weighted urban heat exposure and green cooling accessibility "
           "inequality in Dhaka, Bangladesh (2015-2025). Real data only: Landsat 8/9, WorldPop, OpenStreetMap.")
st.warning("Exploratory results. Analysis units are a 500 m grid over a bounding box, not official ward boundaries, "
           "so the area is larger than the city corporations. Read the Limitations tab before interpreting.")

tab_map, tab_city, tab_units, tab_about = st.tabs(["Map", "City trend & inequality", "Units & download", "About & limitations"])

with tab_map:
    st.sidebar.header("Map controls")
    available = {k: v for k, v in LAYERS.items() if v[0] in units.columns}
    layer = st.sidebar.selectbox("Layer", list(available))
    col, cmap, unit_label = available[layer]
    min_pop = st.sidebar.slider("Minimum population per unit", 0, int(units["pop_total"].max()), 0, step=50)
    only_priority = st.sidebar.checkbox("Only double-burden units", False) if "priority_label" in units else False
    only_hot = st.sidebar.checkbox("Only hot spots", False) if "hotspot_class" in units else False

    df = units[units["pop_total"] >= min_pop].copy()
    if only_priority:
        df = df[df["priority_label"] == "hot + low green access"]
    if only_hot:
        df = df[df["hotspot_class"].astype(str).str.contains("hot", case=False)]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Units shown", f"{len(df):,}")
    c2.metric("Population shown", f"{df['pop_total'].sum():,.0f}")
    if "priority_label" in units:
        pri = units[units["priority_label"] == "hot + low green access"]
        c3.metric("Double-burden units", f"{len(pri):,}")
        c4.metric("People in double-burden units", f"{pri['pop_total'].sum():,.0f}")

    if df.empty:
        st.info("No units match the current filters.")
    else:
        kw = dict(geojson=geojson, locations="unit_idx", featureidkey="properties.unit_idx",
                  hover_name="unit_name", opacity=0.75, zoom=9.6, center={"lat": 23.78, "lon": 90.41},
                  map_style="carto-positron", height=650)
        hover = {c: ":.3f" for c in ["mean_popw_lst_c", "green_access_share", "rel_trend_c_per_yr"] if c in df.columns}
        hover["pop_total"] = ":,.0f"
        if cmap is None:
            fig = px.choropleth_map(df, color=col, color_discrete_map=color_map(df[col].dropna().unique()),
                                    hover_data=hover, **kw)
        else:
            fig = px.choropleth_map(df, color=col, color_continuous_scale=cmap, hover_data=hover,
                                    labels={col: unit_label}, **kw)
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
        st.plotly_chart(fig, use_container_width=True)

with tab_city:
    st.subheader("Citywide pre-monsoon heat exposure by year")
    fig = px.line(city, x="year", y="city_popw_lst_c", markers=True,
                  labels={"city_popw_lst_c": "Population-weighted LST (deg C)", "year": "Year"})
    st.plotly_chart(fig, use_container_width=True)
    if trend is not None and "slope" in trend.columns:
        t = trend.iloc[0]
        st.markdown(f"**Theil-Sen trend:** {t['slope']:+.3f} deg C / year "
                    f"(95% CI {t['slope_lo']:+.2f} to {t['slope_hi']:+.2f}, p = {t['p_value']:.2f}, n = {int(t['n_years'])} years)")
    if "valid_pop_share_city" in city.columns:
        st.subheader("Data coverage by year")
        st.caption("Share of the population living in cells with valid satellite temperature. Low coverage means less reliable years.")
        st.plotly_chart(px.bar(city, x="year", y="valid_pop_share_city", range_y=[0, 1]), use_container_width=True)
    st.subheader("Inequality metrics")
    gap = [c for c in ["heat_gap_hot20_minus_cool20_c"] if c in city.columns]
    ci = [c for c in ["ci_green_access_ranked_by_heat", "ci_ndvi_ranked_by_heat"] if c in city.columns]
    a, b = st.columns(2)
    if gap:
        a.plotly_chart(px.line(city, x="year", y=gap, markers=True, title="Heat gap: hottest 20% minus coolest 20% (deg C)"),
                       use_container_width=True)
    if ci:
        fig = px.line(city, x="year", y=ci, markers=True, title="Concentration index (>0: benefit concentrated in cooler areas)")
        fig.add_hline(y=0, line_dash="dot")
        b.plotly_chart(fig, use_container_width=True)
    with st.expander("Full yearly table"):
        st.dataframe(city, use_container_width=True)

with tab_units:
    st.subheader("Hottest units (population-weighted LST)")
    show = [c for c in ["unit_name", "pop_total", "mean_popw_lst_c", "green_access_share", "rel_trend_c_per_yr",
                        "hotspot_class", "priority_label"] if c in units.columns]
    top = units.sort_values("mean_popw_lst_c", ascending=False)[show].head(50)
    st.dataframe(top, use_container_width=True, hide_index=True)
    st.download_button("Download all units (CSV)", units.drop(columns=[c for c in ["priority_label"] if c in units]).to_csv(index=False),
                       file_name="urbanheat_units.csv", mime="text/csv")

with tab_about:
    st.markdown("""
**Data (all real):** Landsat 8/9 Collection 2 Level 2 (land surface temperature, NDVI), WorldPop 100 m population,
OpenStreetMap green and blue space. See the repository for sources and licences.

**Limitations**
- Land surface temperature at about 10 a.m. is not air temperature or human heat stress.
- Years with few clear satellite scenes are less reliable; check the coverage chart.
- Population is a single WorldPop year held fixed across all years.
- OpenStreetMap completeness varies; access uses straight-line 400 m distance.
- Heat and green access are not income or vulnerability measures. Results describe exposure, not health outcomes.
- Analysis units are a 500 m grid until official ward boundaries are added.

Code, method and full documentation: see the GitHub repository (README, `docs/METHODOLOGY.md`, `docs/LIMITATIONS.md`).
""")
