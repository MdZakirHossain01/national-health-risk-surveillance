import io
import json
import shutil
import zipfile

import pytest
import requests

from cdi_dashboard import cli, pipeline
from cdi_dashboard.figures import FIGURES
from cdi_dashboard.io import download_dataset
from cdi_dashboard.provenance import snapshot_label
from cdi_dashboard.validation import TABLES
from conftest import FIXTURE, ROOT


def test_complete_pipeline_writes_every_output(tmp_path, config):
    assert cli.run_fixture(config, str(FIXTURE), str(tmp_path)) == 0
    for name in TABLES:
        assert (tmp_path / "tables" / f"{name}.csv").exists(), name
    for name in FIGURES.values():
        assert (tmp_path / "figures" / f"{name}.png").exists(), name
        assert json.loads((tmp_path / "figures" / f"{name}.json").read_text())["source_rows"] > 0
    manifest = json.loads((tmp_path / "data" / "metadata" / "manifest.json").read_text())
    assert manifest["snapshot_label"] == "snapshot_not_identical_to_paper"


def test_missing_stratum_marks_figure_unavailable(tmp_path, config, raw):
    source = tmp_path / "no_age.csv"
    raw[raw.StratificationCategory1 != "Age"].to_csv(source, index=False)
    paths = pipeline.Paths(tmp_path)
    df = pipeline.run_clean(source, config, "cdc_current", paths)
    selected = pipeline.run_analyze(df, config, paths)
    pipeline.run_plot(df, config, selected, paths, "test")
    sidecar = json.loads((paths.figures / f"{FIGURES[4]}.json").read_text())
    assert sidecar["available"] is False and "Age" in sidecar["reason"]
    assert not (paths.figures / f"{FIGURES[4]}.png").exists()


def test_cli_commands(tmp_path, monkeypatch, capsys):
    shutil.copy(FIXTURE, tmp_path / "in.csv")
    shutil.copytree(ROOT / "configs", tmp_path / "configs")
    monkeypatch.chdir(tmp_path)
    assert cli.main(["inspect", "--input", "in.csv"]) == 0
    assert cli.main(["all", "--input", "in.csv", "--source", "cdc_current"]) == 0
    assert cli.main(["validate"]) == 0
    assert cli.main(["plot"]) == 0
    assert "validation:" in capsys.readouterr().out


def test_label_requires_matching_checksum():
    source = {"expected_sha256": "abc", "snapshot_label": "pinned"}
    assert snapshot_label(source, "abc") == "pinned"
    assert snapshot_label(source, "xyz") == "snapshot_not_identical_to_paper"


class FakeResponse:
    def __init__(self, body, content_type):
        self.body, self.headers = body, {"content-type": content_type}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, size):
        yield self.body


class FakeSession:
    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)

    def get(self, *args, **kwargs):
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def test_download_retries_unzips_and_caches(tmp_path):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("x.csv", "a,b\n1,2\n")
    session = FakeSession(
        requests.ConnectionError("down"), FakeResponse(buffer.getvalue(), "application/zip")
    )
    target = tmp_path / "cdi.csv"
    source = {"url": "https://example.invalid", "archived": "zip"}
    when = download_dataset(source, target, session=session, sleep=lambda s: None)
    assert target.read_text() == "a,b\n1,2\n"
    assert download_dataset(source, target, session=FakeSession()) == when


def test_download_rejects_html(tmp_path):
    session = FakeSession(FakeResponse(b"<html>", "text/html"))
    with pytest.raises(ValueError, match="Expected a data file"):
        download_dataset({"url": "u", "archived": "none"}, tmp_path / "a.csv", session=session)


def test_dashboard_runs_on_fixture(tmp_path, monkeypatch, config):
    from streamlit.testing.v1 import AppTest

    shutil.copytree(ROOT / "configs", tmp_path / "configs")
    paths = pipeline.Paths(tmp_path)
    pipeline.run_clean(FIXTURE, config, "cdc_current", paths)
    monkeypatch.chdir(tmp_path)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    assert app.metric[0].value != "0"
