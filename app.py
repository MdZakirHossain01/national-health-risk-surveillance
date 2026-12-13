"""Streamlit dashboard over the cleaned CDI file. Run: streamlit run app.py"""

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

from cdi_dashboard.config import load_config  # noqa: E402
from cdi_dashboard.scope import COMPARABILITY_KEYS, filter_scope  # noqa: E402
from cdi_dashboard.summaries import relative_interval_width, summarize_footnotes  # noqa: E402

DATA = Path("data/processed/cdi_clean.parquet")
MANIFEST = Path("data/metadata/manifest.json")
FILTERS = {
    "Topic": "topic",
    "Question": "question",
    "Year": "year_start",
    "Location": "locationdesc",
    "Data source": "datasource",
    "Measure type": "datavaluetype",
    "Unit": "datavalueunit",
    "Stratification group": "stratificationcategory1",
}

st.set_page_config(page_title="Cancer and Kidney Disease Surveillance", layout="wide")


@st.cache_data(show_spinner="Loading cleaned data")
def load() -> pd.DataFrame:
    return filter_scope(pd.read_parquet(DATA), load_config())


st.title("Cancer and kidney disease indicators, United States")
if not DATA.exists():
    st.warning(
        "No processed data yet. Run `python -m cdi_dashboard.cli download` and then "
        "`python -m cdi_dashboard.cli all`."
    )
    st.stop()

manifest = json.loads(MANIFEST.read_text())
st.caption(
    f"Fixed snapshot, not live data. {manifest['snapshot_label']}; "
    f"{manifest['year_min']}-{manifest['year_max']}; SHA-256 {manifest['sha256'][:12]}…"
)
df = load()
active: dict[str, list] = {}
view = df
for label, column in FILTERS.items():
    default = [sorted(view["topic"].unique())[0]] if column == "topic" else []
    chosen = st.sidebar.multiselect(label, sorted(view[column].unique()), default=default)
    if chosen:
        view, active[label] = view[view[column].isin(chosen)], chosen
for label, category in (("Sex", "Gender"), ("Age group", "Age")):
    options = sorted(df.loc[df["stratificationcategory1"] == category, "stratification1"].unique())
    chosen = st.sidebar.multiselect(
        label,
        options,
        disabled=not options,
        help=None if options else f"No {label.lower()} rows exist",
    )
    if chosen:
        view, active[label] = view[view["stratification1"].isin(chosen)], chosen
status = st.sidebar.radio("Suppression status", ["All", "Reported", "Suppressed"])
if status != "All":
    view = view[view["is_suppressed"] == (status == "Suppressed")]
    active["Suppression"] = [status]

st.metric("Records", f"{len(view):,}")
st.write("**Active filters:**", active or "none (all cancer and kidney rows)")
if view.empty:
    st.info("No records match these filters.")
    st.stop()

mixed = [k for k in COMPARABILITY_KEYS if view[k].nunique() > 1]
trend, states, groups, notes, precision, table, limits = st.tabs(
    ["Trend", "States", "Demographics", "Footnotes", "Precision", "Data", "Data limitations"]
)


def comparable() -> bool:
    if mixed:
        st.info(
            "Narrow the filters until one value remains for: "
            + ", ".join(mixed)
            + ". Different measures are never pooled."
        )
    return not mixed


numeric = view.dropna(subset=["data_value_num"])
with trend:
    if comparable() and not numeric.empty:
        series = numeric.sort_values("year_start")
        if "Location" not in active:
            series = series[series["locationabbr"] == "US"]
            st.caption("National values. Choose locations in the sidebar to compare states.")
        st.plotly_chart(
            px.line(
                series,
                x="year_start",
                y="data_value_num",
                color="locationdesc",
                line_dash="stratification1",
                markers=True,
            )
        )
with states:
    if comparable() and not numeric.empty:
        latest = numeric[numeric["year_start"] == numeric["year_start"].max()]
        group = (
            "Overall"
            if "Overall" in set(latest["stratification1"])
            else (sorted(latest["stratification1"].unique())[0])
        )
        latest = latest[latest["stratification1"] == group]
        st.caption(f"Latest start year, group: {group}")
        st.plotly_chart(
            px.bar(
                latest.sort_values("data_value_num", ascending=False),
                x="locationabbr",
                y="data_value_num",
            )
        )
with groups:
    if comparable() and not numeric.empty:
        national = numeric
        if "Location" not in active:
            national = numeric[numeric["locationabbr"] == "US"]
        st.plotly_chart(
            px.bar(
                national,
                x="year_start",
                y="data_value_num",
                color="stratification1",
                barmode="group",
                hover_data=["locationdesc"],
            )
        )
with notes:
    st.plotly_chart(
        px.line(summarize_footnotes(view), x="year_start", y="footnote_records", markers=True)
    )
with precision:
    st.caption(
        "Derived proxy: (upper limit − lower limit) / estimate. Lower is more precise. "
        "It is not a CDC field and not a probability of being correct."
    )
    widths = relative_interval_width(view).dropna(subset=["relative_interval_width"])
    if widths.empty:
        st.info("No confidence intervals in this selection.")
    else:
        summary = widths.groupby(["topic", "question"], as_index=False)[
            "relative_interval_width"
        ].median()
        st.plotly_chart(
            px.bar(
                summary, x="relative_interval_width", y="question", color="topic", orientation="h"
            )
        )
with table:
    columns = [
        "year_start",
        "year_end",
        "locationdesc",
        "question",
        "datavaluetype",
        "datavalueunit",
        "stratification1",
        "datavalue",
        "lowconfidencelimit",
        "highconfidencelimit",
        "datavaluefootnote",
    ]
    st.dataframe(view[columns].head(5000))
    st.caption("First 5,000 rows. Download the selection for the rest.")
    st.download_button("Download CSV", view[columns].to_csv(index=False), "selection.csv")
with limits:
    st.markdown(
        "- Aggregate public surveillance data. Nothing here describes an individual patient.\n"
        "- Indicators, sources and measure types differ; compare only like with like.\n"
        "- Several series are overlapping multi-year averages.\n"
        "- Suppressed values are kept and flagged, never imputed.\n"
        "- A change in a rate is not by itself evidence of a change in disease risk.\n"
        "- Age-group options appear only if the loaded file contains them."
    )
