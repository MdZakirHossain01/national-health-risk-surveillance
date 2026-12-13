import pandas as pd
import pytest

from cdi_dashboard.summaries import (
    percentile_rank,
    precision_summary,
    relative_interval_width,
    summarize_footnotes,
)


def test_footnotes_counted_per_year(cleaned):
    table = summarize_footnotes(cleaned).set_index("year_start")
    assert table.loc[2021, "footnote_records"] == 1
    assert table.loc[2020, "footnote_records"] == 1
    assert table.total_records.sum() == len(cleaned)


def test_relative_width_handles_zero_estimate():
    frame = pd.DataFrame(
        {
            "data_value_num": [10.0, 0.0],
            "low_confidence_limit_num": [9.0, 0.0],
            "high_confidence_limit_num": [11.0, 1.0],
        }
    )
    widths = relative_interval_width(frame).relative_interval_width
    assert widths.iloc[0] == pytest.approx(0.2)
    assert pd.isna(widths.iloc[1])


def test_relative_width_needs_its_columns():
    with pytest.raises(ValueError, match="Missing fields"):
        relative_interval_width(pd.DataFrame({"data_value_num": [1.0]}))


def test_percentile_rank_matches_tableau_definition():
    assert percentile_rank(pd.Series([5, 1, 9])).tolist() == [50.0, 0.0, 100.0]


def test_percentile_grows_with_row_count_not_precision(cleaned):
    doubled = pd.concat([cleaned, cleaned[cleaned.locationabbr == "VT"]], ignore_index=True)
    before = precision_summary(cleaned, "locationdesc").set_index("name")
    after = precision_summary(doubled, "locationdesc").set_index("name")
    column = "summed_high_confidence_limit"
    assert after.loc["Vermont", column] == 2 * before.loc["Vermont", column]
    width = "median_relative_interval_width"
    assert after.loc["Vermont", width] == pytest.approx(before.loc["Vermont", width])
