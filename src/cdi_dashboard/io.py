"""Download the CDI file (streaming, retried, cached) and read it without type guessing."""

import json
import shutil
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

RETRIES = 4
TIMEOUT_SECONDS = 120


def read_raw(path: str | Path) -> pd.DataFrame:
    """Everything as text: suppression markers must survive until explicitly parsed."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _stream_to(url: str, target: Path, session: requests.Session) -> None:
    with session.get(url, stream=True, timeout=TIMEOUT_SECONDS) as response:
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if "html" in content_type:
            raise ValueError(f"Expected a data file from {url}, got {content_type}")
        with open(target, "wb") as handle:
            for block in response.iter_content(1 << 20):
                handle.write(block)


def download_dataset(
    source: dict,
    target: str | Path,
    session: requests.Session | None = None,
    sleep=time.sleep,
    force: bool = False,
) -> str | None:
    """Fetch the configured source into ``target``; return the retrieval time (UTC).

    A cached file is reused. Its original retrieval time is read from the sidecar.
    """
    target = Path(target)
    stamp = target.with_suffix(".retrieved.json")
    if target.exists() and not force:
        return json.loads(stamp.read_text())["retrieved_at_utc"] if stamp.exists() else None
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    session = session or requests.Session()
    for attempt in range(1, RETRIES + 1):
        try:
            _stream_to(source["url"], partial, session)
            break
        except requests.RequestException:
            partial.unlink(missing_ok=True)
            if attempt == RETRIES:
                raise
            sleep(2**attempt)
    if source.get("archived") == "zip":
        with zipfile.ZipFile(partial) as archive:
            members = [m for m in archive.namelist() if m.lower().endswith(".csv")]
            if len(members) != 1:
                raise ValueError(f"Expected one CSV in the archive, found {members}")
            with archive.open(members[0]) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
        partial.unlink()
    else:
        partial.replace(target)
    retrieved = datetime.now(timezone.utc).isoformat(timespec="seconds")
    stamp.write_text(json.dumps({"retrieved_at_utc": retrieved}), encoding="utf-8")
    return retrieved
