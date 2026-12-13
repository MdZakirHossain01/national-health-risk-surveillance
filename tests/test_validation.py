import pandas as pd

from cdi_dashboard.validation import data_checks, duplicate_rows


def status(checks):
    return {c["check"]: c["status"] for c in checks}


def test_clean_fixture_passes(cleaned):
    assert set(status(data_checks(cleaned, 2001, 2021)).values()) == {"pass"}


def test_duplicates_reported(cleaned):
    doubled = pd.concat([cleaned, cleaned.head(1)], ignore_index=True)
    assert len(duplicate_rows(doubled)) == 2
    assert status(data_checks(doubled, 2001, 2021))["duplicate_keys"] == "warn"


def test_inverted_interval_and_year_bounds_fail(cleaned):
    broken = cleaned.copy()
    broken.loc[0, "high_confidence_limit_num"] = -1.0
    result = status(data_checks(broken, 2010, 2021))
    assert result["interval_order"] == "fail"
    assert result["years_within_bounds"] == "fail"
