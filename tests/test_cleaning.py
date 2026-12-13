import pandas as pd
import pytest

from cdi_dashboard.cleaning import SchemaError, clean_frame, normalize_columns, parse_numeric


def test_normalize_columns_keeps_input_unchanged():
    frame = pd.DataFrame(columns=[" Year Start ", "Data-Value"])
    assert list(normalize_columns(frame).columns) == ["year_start", "data_value"]
    assert list(frame.columns) == [" Year Start ", "Data-Value"]


def test_parse_numeric_marks_suppression_and_thousands():
    numbers, suppressed = parse_numeric(
        pd.Series(["1,234", "*", "", "No data", "7.5", "Yes"]), ["*", "No data"]
    )
    assert numbers.tolist()[0] == 1234
    assert numbers.iloc[4] == 7.5
    assert numbers.iloc[[1, 2, 3, 5]].isna().all()
    assert suppressed.tolist() == [False, True, True, True, False, False]


def test_suppressed_rows_are_kept_and_never_numeric(raw, cleaned):
    assert len(cleaned) == len(raw)
    guam = cleaned[cleaned.locationabbr == "GU"].iloc[0]
    assert guam.is_suppressed and pd.isna(guam.data_value_num)
    assert guam.datavalue == "*"
    assert not (cleaned.is_suppressed & cleaned.data_value_num.notna()).any()


def test_quality_flags(cleaned):
    assert int(cleaned.has_footnote.sum()) == 2
    assert cleaned.has_confidence_interval.sum() > 0
    assert cleaned.is_numeric_value.sum() == len(cleaned) - 2


def test_missing_column_fails_loudly(raw, config):
    with pytest.raises(SchemaError, match="highconfidencelimit"):
        clean_frame(raw.drop(columns=["HighConfidenceLimit"]), config)
