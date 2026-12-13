"""Checksums and the machine-readable snapshot manifest."""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def snapshot_label(source: dict, checksum: str) -> str:
    """A file that differs from the pinned checksum is never labelled as the paper's file."""
    expected = source.get("expected_sha256")
    if expected and checksum == expected:
        return source["snapshot_label"]
    return "snapshot_not_identical_to_paper"


def build_manifest(path: Path, frame: pd.DataFrame, source: dict, retrieved_at: str | None) -> dict:
    checksum = sha256_file(path)
    years = pd.to_numeric(frame["yearstart"], errors="coerce")
    return {
        "source_url": source.get("url"),
        "source_page": source.get("page"),
        "dataset_id": source.get("official_dataset_id"),
        "retrieved_at_utc": retrieved_at,
        "manifest_written_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "file_name": path.name,
        "file_size_bytes": path.stat().st_size,
        "sha256": checksum,
        "row_count": int(len(frame)),
        "column_count": int(frame.shape[1]),
        "columns": list(frame.columns),
        "year_min": int(years.min()),
        "year_max": int(years.max()),
        "snapshot_label": snapshot_label(source, checksum),
    }


def write_json(path: str | Path, payload: dict) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
