"""Column normalisation, numeric parsing and quality flags. Raw text columns are never altered."""

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = (
    "yearstart",
    "yearend",
    "locationabbr",
    "locationdesc",
    "datasource",
    "topic",
    "question",
    "response",
    "datavalueunit",
    "datavaluetype",
    "datavalue",
    "datavaluealt",
    "datavaluefootnotesymbol",
    "datavaluefootnote",
    "lowconfidencelimit",
    "highconfidencelimit",
    "stratificationcategory1",
    "stratification1",
)
TRIMMED_COLUMNS = (
    "locationabbr",
    "locationdesc",
    "datasource",
    "topic",
    "question",
    "datavalueunit",
    "datavaluetype",
    "stratificationcategory1",
    "stratification1",
)


class SchemaError(ValueError):
    """The input file does not have the columns the analysis depends on."""


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = (
        out.columns.astype(str)
        .str.strip()
        .str.replace(r"[^A-Za-z0-9]+", "_", regex=True)
        .str.strip("_")
        .str.lower()
    )
    return out


def require_columns(df: pd.DataFrame) -> None:
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise SchemaError(
            f"Input is missing required columns {missing}. Found: {sorted(df.columns)}. "
            "The CDC portal may have changed its schema; see reports/reproducibility_notes.md."
        )


def parse_numeric(series: pd.Series, suppression_markers: list[str]):
    text = series.astype("string").str.strip()
    suppressed = text.isin(suppression_markers) | text.isna() | text.eq("")
    suppressed = suppressed.fillna(True).astype(bool)
    numeric = pd.to_numeric(text.str.replace(",", "", regex=False), errors="coerce")
    return numeric.astype("float64").mask(suppressed), suppressed


def clean_frame(raw: pd.DataFrame, config: dict) -> pd.DataFrame:
    out = normalize_columns(raw)
    require_columns(out)
    markers = config["analysis"]["suppress_markers"]
    for column in TRIMMED_COLUMNS:
        out[column] = out[column].astype("string").str.strip().fillna("").astype(str)
    out["year_start"] = pd.to_numeric(out["yearstart"], errors="raise").astype("int64")
    out["year_end"] = pd.to_numeric(out["yearend"], errors="raise").astype("int64")

    primary, fallback = ("datavaluealt", "datavalue")
    if not config["analysis"]["prefer_data_value_alt"]:
        primary, fallback = fallback, primary
    value, _ = parse_numeric(out[primary], markers)
    other, _ = parse_numeric(out[fallback], markers)
    # A suppression marker in either column wins over a number in the other one.
    marked = np.zeros(len(out), dtype=bool)
    for column in ("datavalue", "datavaluealt"):
        marked |= (
            out[column].astype("string").str.strip().isin(markers).fillna(False).to_numpy(bool)
        )
    out["data_value_num"] = value.fillna(other).mask(marked)
    out["low_confidence_limit_num"] = parse_numeric(out["lowconfidencelimit"], markers)[0]
    out["high_confidence_limit_num"] = parse_numeric(out["highconfidencelimit"], markers)[0]
    blank = out["datavalue"].astype("string").str.strip().fillna("").eq("").to_numpy(bool)
    out["is_suppressed"] = marked | (blank & out["data_value_num"].isna().to_numpy())
    out["has_footnote"] = (
        out["datavaluefootnote"].astype("string").str.strip().fillna("").ne("").astype(bool)
    )
    out["has_confidence_interval"] = (
        out["low_confidence_limit_num"].notna() & out["high_confidence_limit_num"].notna()
    )
    out["is_numeric_value"] = out["data_value_num"].notna()
    return out
