"""Tables behind the figures."""

import numpy as np
import pandas as pd

DIMENSIONS = (
    "question",
    "datavaluetype",
    "datavalueunit",
    "datasource",
    "stratificationcategory1",
    "stratification1",
    "locationabbr",
    "locationdesc",
    "year_start",
    "year_end",
)
VALUES = (
    "data_value_num",
    "low_confidence_limit_num",
    "high_confidence_limit_num",
    "is_suppressed",
    "datavaluefootnote",
)


def series_table(df: pd.DataFrame) -> pd.DataFrame:
    """One row per source record with every dimension that identifies it."""
    return df[[*DIMENSIONS, *VALUES]].sort_values(
        ["year_start", "locationabbr", "stratification1"], ignore_index=True
    )


def summarize_footnotes(df: pd.DataFrame) -> pd.DataFrame:
    note = df["datavaluefootnote"].astype("string").str.strip().fillna("")
    return (
        df.assign(has_footnote=note.ne("").astype(bool))
        .groupby("year_start", as_index=False)
        .agg(footnote_records=("has_footnote", "sum"), total_records=("has_footnote", "size"))
        .assign(footnote_share=lambda t: (t.footnote_records / t.total_records).round(4))
    )


def footnote_text_counts(df: pd.DataFrame) -> pd.DataFrame:
    noted = df[df["datavaluefootnote"].str.strip().ne("")]
    return (
        noted.groupby(["datavaluefootnote", "year_start"], as_index=False)
        .size()
        .rename(columns={"size": "records"})
    )


def relative_interval_width(df: pd.DataFrame) -> pd.DataFrame:
    """Derived precision proxy: interval width divided by the estimate. Not a CDC field."""
    required = {"data_value_num", "low_confidence_limit_num", "high_confidence_limit_num"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing fields for precision proxy: {sorted(missing)}")
    out = df.copy()
    denominator = out["data_value_num"].abs().replace(0, np.nan)
    out["relative_interval_width"] = (
        out["high_confidence_limit_num"] - out["low_confidence_limit_num"]
    ) / denominator
    return out


def percentile_rank(values: pd.Series) -> pd.Series:
    """Tableau PERCENTILE rank: (rank - 1) / (n - 1), 0 for the smallest, 100 for the largest."""
    if len(values) < 2:
        return pd.Series(100.0, index=values.index)
    return (values.rank(method="min") - 1) / (len(values) - 1) * 100


def precision_summary(df: pd.DataFrame, level: str) -> pd.DataFrame:
    """Two views per state or topic.

    ``percentile_of_summed_high_limit`` is what the paper's Figures 6 and 7 plot. It grows with
    the number and size of the rows, so it is not a measure of reliability.
    ``median_relative_interval_width`` is the precision proxy added here.
    """
    with_width = relative_interval_width(df)
    out = with_width.groupby(level).agg(
        rows=("year_start", "size"),
        rows_with_high_limit=("high_confidence_limit_num", "count"),
        summed_high_confidence_limit=("high_confidence_limit_num", "sum"),
        median_relative_interval_width=("relative_interval_width", "median"),
    )
    out["percentile_of_summed_high_limit"] = percentile_rank(
        out["summed_high_confidence_limit"]
    ).round(1)
    return out.reset_index().rename(columns={level: "name"}).assign(level=level)


def year_topic_measure_summary(df: pd.DataFrame) -> pd.DataFrame:
    keys = ["year_start", "topic", "question", "datavaluetype", "datavalueunit"]
    return df.groupby(keys, as_index=False).agg(
        rows=("year_start", "size"),
        numeric_rows=("data_value_num", "count"),
        suppressed_rows=("is_suppressed", "sum"),
    )


def schema_and_missingness(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for column in df.columns:
        series = df[column]
        blank = series.isna() | (series.astype("string").str.strip() == "")
        rows.append(
            {
                "column": column,
                "dtype": str(series.dtype),
                "missing_or_blank": int(blank.fillna(True).sum()),
                "unique_values": int(series.nunique(dropna=True)),
            }
        )
    return pd.DataFrame(rows)
