"""Clean, analyze, plot and validate."""

from pathlib import Path

import pandas as pd

from . import figures, summaries, validation
from .cleaning import clean_frame, normalize_columns
from .io import read_raw
from .provenance import build_manifest, write_json
from .scope import IncompatibleSeries, filter_scope, scope_match_summary, select_series

SERIES_TABLES = {
    "cancer_trend": "table_05_cancer_trend",
    "kidney_states": "table_06_kidney_state_comparison",
    "cancer_sex": "table_07_cancer_by_sex_year",
    "kidney_age": "table_08_kidney_by_age",
}


class Paths:
    def __init__(self, root: str | Path = "."):
        root = Path(root)
        self.processed = root / "data" / "processed" / "cdi_clean.parquet"
        self.manifest = root / "data" / "metadata" / "manifest.json"
        self.tables = root / "tables"
        self.figures = root / "figures"
        for folder in (self.processed.parent, self.manifest.parent, self.tables, self.figures):
            folder.mkdir(parents=True, exist_ok=True)


def _write(table: pd.DataFrame, paths: Paths, name: str) -> None:
    table.to_csv(paths.tables / f"{name}.csv", index=False, lineterminator="\n")


def run_clean(
    input_path: Path, config: dict, source_name: str, paths: Paths, retrieved_at: str | None = None
) -> pd.DataFrame:
    raw = read_raw(input_path)
    source = config["source"][source_name]
    manifest = build_manifest(input_path, normalize_columns(raw), source, retrieved_at)
    cleaned = clean_frame(raw, config)
    write_json(paths.manifest, manifest)
    cleaned.to_parquet(paths.processed, index=False)
    flat = {k: v for k, v in manifest.items() if k != "columns"}
    _write(
        pd.DataFrame({"field": list(flat), "value": list(flat.values())}),
        paths,
        "table_01_dataset_provenance",
    )
    _write(summaries.schema_and_missingness(raw), paths, "table_02_schema_and_missingness")
    return cleaned


def _series(df: pd.DataFrame, config: dict, key: str, paths: Paths):
    """Return (comparable rows, "") or (None, reason)."""
    spec = config["series"][key]
    try:
        rows = select_series(df, spec)
    except IncompatibleSeries as error:
        error.rows.head(1000).to_csv(paths.tables / f"diagnostic_{key}.csv", index=False)
        return None, str(error)
    if rows["data_value_num"].notna().sum() == 0:
        present = sorted(df["stratificationcategory1"].unique())
        return None, (
            f"No numeric rows match the configured series. It needs stratification "
            f"'{spec['stratificationcategory1']}'; the file has {present}."
        )
    return rows, ""


def run_analyze(df: pd.DataFrame, config: dict, paths: Paths) -> dict:
    scoped = filter_scope(df, config)
    matches = scope_match_summary(scoped)
    print(matches.to_string(index=False))
    _write(matches, paths, "table_03_scope_match_summary")
    _write(
        summaries.year_topic_measure_summary(scoped),
        paths,
        "table_04_year_topic_question_measure_summary",
    )
    selected = {}
    for key, name in SERIES_TABLES.items():
        rows, reason = _series(scoped, config, key, paths)
        selected[key] = (rows, reason)
        table = (
            summaries.series_table(rows)
            if rows is not None
            else pd.DataFrame([{"status": "unavailable", "reason": reason}])
        )
        _write(table, paths, name)
    _write(summaries.summarize_footnotes(df), paths, "table_09_footnotes_by_year")
    _write(summaries.footnote_text_counts(df), paths, "supplement_footnote_text_by_year")
    precision = pd.concat(
        [summaries.precision_summary(df, "locationdesc"), summaries.precision_summary(df, "topic")],
        ignore_index=True,
    )
    _write(precision, paths, "table_10_precision_or_confidence_summary")
    return selected


def run_plot(df: pd.DataFrame, config: dict, selected: dict, paths: Paths, label: str) -> None:
    dpi = config["output"]["dpi"]
    for number, key in zip((1, 2, 3, 4), SERIES_TABLES, strict=True):
        rows, reason = selected[key]
        meta = {"snapshot_label": label, "filters": config["series"][key]}
        if rows is None:
            figures.mark_unavailable(number, paths.figures, reason, meta)
            continue
        meta["source_rows"] = int(len(rows))
        figures.plot_figure(number, summaries.series_table(rows), paths.figures, dpi, meta)
    notes = summaries.summarize_footnotes(df)
    states = summaries.precision_summary(df, "locationdesc")
    topics = summaries.precision_summary(df, "topic")
    meta = {"snapshot_label": label, "filters": "all rows, all topics", "source_rows": int(len(df))}
    for number, table in ((5, notes), (6, states), (7, topics)):
        figures.plot_figure(number, table, paths.figures, dpi, meta)
    figures.plot_integrated(topics, states, notes, paths.figures, dpi, meta)


def run_validate(df: pd.DataFrame, config: dict, paths: Paths) -> pd.DataFrame:
    report = pd.DataFrame(
        validation.data_checks(df, config["source"]["year_min"], config["source"]["year_max"])
        + validation.output_checks(paths.tables, paths.figures)
    )
    _write(report, paths, "table_11_validation_report")
    duplicates = validation.duplicate_rows(df)
    if len(duplicates):
        duplicates.head(1000).to_csv(paths.tables / "diagnostic_duplicates.csv", index=False)
    return report
