"""Load the YAML analysis configuration."""

from pathlib import Path

import yaml

DEFAULT_CONFIG = Path("configs/analysis.yaml")
REQUIRED_SECTIONS = ("source", "scope", "analysis", "series", "output")


def load_config(path: str | Path = DEFAULT_CONFIG) -> dict:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    missing = [s for s in REQUIRED_SECTIONS if s not in (data or {})]
    if missing:
        raise ValueError(f"Config {path} is missing sections: {missing}")
    return data
