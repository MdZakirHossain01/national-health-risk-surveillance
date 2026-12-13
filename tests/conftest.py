from pathlib import Path

import pytest

from cdi_dashboard.cleaning import clean_frame
from cdi_dashboard.config import load_config
from cdi_dashboard.io import read_raw

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "cdi_small.csv"


@pytest.fixture
def config():
    return load_config(ROOT / "configs" / "analysis.yaml")


@pytest.fixture
def raw():
    return read_raw(FIXTURE)


@pytest.fixture
def cleaned(raw, config):
    return clean_frame(raw, config)
