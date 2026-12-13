import pytest

from cdi_dashboard.scope import (
    IncompatibleSeries,
    filter_scope,
    scope_match_summary,
    select_series,
)


def test_scope_keeps_only_cancer_and_kidney(cleaned, config):
    scoped = filter_scope(cleaned, config)
    assert set(scoped.topic) == {"Cancer", "Chronic Kidney Disease"}
    assert len(scope_match_summary(scoped)) == 2


def test_configured_series_are_comparable(cleaned, config):
    rows = select_series(cleaned, config["series"]["kidney_states"])
    assert set(rows.datavaluetype) == {"Age-adjusted Prevalence"}
    assert set(rows.year_start) == {2021}


def test_mixed_measures_are_refused(cleaned):
    with pytest.raises(IncompatibleSeries, match="datavaluetype") as error:
        select_series(cleaned, {"topic": "Chronic Kidney Disease"})
    assert len(error.value.rows) > 0
