"""Command line entry point: python -m cdi_dashboard.cli <command>."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

import pandas as pd

from . import pipeline
from .cleaning import normalize_columns, require_columns
from .config import DEFAULT_CONFIG, load_config
from .io import download_dataset, read_raw

COMMANDS = ("download", "inspect", "clean", "analyze", "plot", "validate", "all")
RAW = "data/raw/cdi.csv"


def inspect(path: str) -> None:
    df = normalize_columns(read_raw(path))
    require_columns(df)
    print(f"rows={len(df):,} columns={df.shape[1]}")
    print(
        f"years={df.yearstart.min()}-{df.yearstart.max()} "
        f"locations={df.locationabbr.nunique()} exact_duplicate_rows={int(df.duplicated().sum())}"
    )
    for column in (
        "topic",
        "datasource",
        "datavaluetype",
        "datavalueunit",
        "stratificationcategory1",
        "datavaluefootnotesymbol",
    ):
        print(f"\n[{column}]\n{df[column].value_counts().to_string()}")


def _processed(paths: pipeline.Paths) -> tuple[pd.DataFrame, str]:
    if not paths.processed.exists():
        raise SystemExit("No cleaned data. Run: python -m cdi_dashboard.cli clean --input <csv>")
    label = json.loads(paths.manifest.read_text())["snapshot_label"]
    return pd.read_parquet(paths.processed), label


def _report(report: pd.DataFrame) -> int:
    print(report.to_string(index=False))
    counts = report.status.value_counts().to_dict()
    print(f"validation: {counts}")
    return 1 if counts.get("fail") else 0


def run_fixture(config: dict, fixture: str, root: str) -> int:
    paths = pipeline.Paths(root)
    df = pipeline.run_clean(Path(fixture), config, "cdc_current", paths)
    selected = pipeline.run_analyze(df, config, paths)
    pipeline.run_plot(df, config, selected, paths, "synthetic_fixture")
    return _report(pipeline.run_validate(df, config, paths))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cdi_dashboard")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--input", default=RAW)
    parser.add_argument("--source", choices=("paper_mirror", "cdc_current"))
    parser.add_argument("--root", default=".")
    parser.add_argument("--fixture", action="store_true", help="validate on the synthetic fixture")
    parser.add_argument("--force", action="store_true", help="download again")
    args = parser.parse_args(argv)
    config = load_config(args.config)
    source = args.source or config["source"]["default"]
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if args.command == "validate" and args.fixture:
        with tempfile.TemporaryDirectory() as tmp:
            return run_fixture(config, "tests/fixtures/cdi_small.csv", tmp)
    if args.command == "download":
        when = download_dataset(config["source"][source], args.input, force=args.force)
        print(f"saved {args.input} (retrieved {when})")
        return 0
    if args.command == "inspect":
        inspect(args.input)
        return 0

    paths = pipeline.Paths(args.root)
    if args.command in ("clean", "all"):
        retrieved = None
        if Path(args.input).with_suffix(".retrieved.json").exists():
            retrieved = download_dataset(config["source"][source], args.input)
        df = pipeline.run_clean(Path(args.input), config, source, paths, retrieved)
        label = json.loads(paths.manifest.read_text())["snapshot_label"]
        print(f"cleaned {len(df):,} rows; snapshot={label}; output={paths.processed}")
        if args.command == "clean":
            return 0
    df, label = _processed(paths)
    if args.command == "validate":
        return _report(pipeline.run_validate(df, config, paths))
    selected = pipeline.run_analyze(df, config, paths)
    if args.command in ("plot", "all"):
        pipeline.run_plot(df, config, selected, paths, label)
        print(f"figures: {paths.figures}")
    print(f"tables: {paths.tables}")
    if args.command == "all":
        return _report(pipeline.run_validate(df, config, paths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
