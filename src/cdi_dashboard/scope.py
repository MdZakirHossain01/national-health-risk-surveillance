"""Paper scope (cancer and kidney) and selection of comparable series."""

import re

import pandas as pd

# A plotted series must hold one value of each of these.
COMPARABILITY_KEYS = (
    "question",
    "datavaluetype",
    "datavalueunit",
    "datasource",
    "response",
    "stratificationcategory1",
)


class IncompatibleSeries(ValueError):
    def __init__(self, message: str, rows: pd.DataFrame):
        super().__init__(message)
        self.rows = rows


def _matches(column: pd.Series, patterns: list[str]) -> pd.Series:
    joined = "|".join(re.escape(p) for p in patterns)
    return column.str.contains(joined, case=False, regex=True, na=False)


def filter_scope(df: pd.DataFrame, config: dict) -> pd.DataFrame:
    scope = config["scope"]
    keep = _matches(df["topic"], scope["topic_patterns"]) | _matches(
        df["question"], scope["question_patterns"]
    )
    keep &= df["datavalueunit"].isin(scope["allowed_units"])
    keep &= df["year_start"].between(config["source"]["year_min"], config["source"]["year_max"])
    return df[keep]


def scope_match_summary(df: pd.DataFrame) -> pd.DataFrame:
    """The matched Topic and Question values, printed before any analysis."""
    return (
        df.groupby(["topic", "question"], as_index=False)
        .agg(
            rows=("year_start", "size"),
            first_year=("year_start", "min"),
            last_year=("year_start", "max"),
        )
        .sort_values(["topic", "question"], ignore_index=True)
    )


def select_series(df: pd.DataFrame, spec: dict) -> pd.DataFrame:
    """Filter to exact values, then refuse anything that is still mixed."""
    out = df
    for column, value in spec.items():
        if column == "year":
            continue
        out = out[out[column] == value]
    if spec.get("year") == "latest" and len(out):
        out = out[out["year_start"] == out["year_start"].max()]
    elif isinstance(spec.get("year"), int):
        out = out[out["year_start"] == spec["year"]]
    check_comparable(out)
    return out


def check_comparable(df: pd.DataFrame) -> None:
    mixed = {k: sorted(df[k].unique())[:6] for k in COMPARABILITY_KEYS if df[k].nunique() > 1}
    if mixed:
        raise IncompatibleSeries(f"Series mixes incompatible values: {mixed}", df)
