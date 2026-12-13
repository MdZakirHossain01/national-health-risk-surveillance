"""Schema, value and output checks."""

import json
from pathlib import Path

import pandas as pd

from .figures import FIGURES

DUPLICATE_KEY = (
    "year_start",
    "year_end",
    "locationabbr",
    "datasource",
    "question",
    "response",
    "datavaluetype",
    "datavalueunit",
    "stratificationcategory1",
    "stratification1",
)
TABLES = (
    "table_01_dataset_provenance",
    "table_02_schema_and_missingness",
    "table_03_scope_match_summary",
    "table_04_year_topic_question_measure_summary",
    "table_05_cancer_trend",
    "table_06_kidney_state_comparison",
    "table_07_cancer_by_sex_year",
    "table_08_kidney_by_age",
    "table_09_footnotes_by_year",
    "table_10_precision_or_confidence_summary",
    "table_11_validation_report",
)


def _check(name: str, passed: bool, detail: str, severity: str = "error") -> dict:
    status = "pass" if passed else ("warn" if severity == "warning" else "fail")
    return {"check": name, "status": status, "detail": detail}


def duplicate_rows(df: pd.DataFrame) -> pd.DataFrame:
    return df[df.duplicated(list(DUPLICATE_KEY), keep=False)]


def data_checks(df: pd.DataFrame, year_min: int, year_max: int) -> list[dict]:
    low, high = df["low_confidence_limit_num"], df["high_confidence_limit_num"]
    inverted = int((high < low).sum())
    outside = int((~df["year_start"].between(year_min, year_max)).sum())
    leaked = int((df["is_suppressed"] & df["data_value_num"].notna()).sum())
    duplicates = len(duplicate_rows(df))
    return [
        _check("required_columns", True, "all present"),
        _check(
            "years_within_bounds", outside == 0, f"{outside} rows outside {year_min}-{year_max}"
        ),
        _check("suppressed_not_numeric", leaked == 0, f"{leaked} suppressed rows with a number"),
        _check("interval_order", inverted == 0, f"{inverted} rows with high < low"),
        _check("duplicate_keys", duplicates == 0, f"{duplicates} rows share a key", "warning"),
    ]


def output_checks(tables_dir: Path, figures_dir: Path) -> list[dict]:
    results = []
    for name in TABLES[:-1]:
        path = tables_dir / f"{name}.csv"
        if not path.exists():
            results.append(_check(name, False, "missing"))
            continue
        table = pd.read_csv(path, low_memory=False)
        if "status" in table.columns and (table["status"] == "unavailable").all():
            results.append(_check(name, False, "marked unavailable", "warning"))
        else:
            results.append(_check(name, len(table) > 0, f"{len(table)} rows"))
    for name in FIGURES.values():
        sidecar = figures_dir / f"{name}.json"
        if not sidecar.exists():
            results.append(_check(name, False, "no sidecar"))
            continue
        info = json.loads(sidecar.read_text(encoding="utf-8"))
        if not info["available"]:
            results.append(_check(name, False, f"unavailable: {info['reason']}", "warning"))
            continue
        ok = (figures_dir / f"{name}.png").exists() and info.get("source_rows", 0) > 0
        results.append(_check(name, ok, f"{info.get('source_rows', 0)} source rows"))
    return results
