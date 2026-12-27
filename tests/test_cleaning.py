import numpy as np
import pandas as pd
import pytest

from bakery_pipeline.cleaning import (
    clean_currency_string,
    clean_numeric_string,
    clean_percent_as_fraction,
    filter_smg_score_rows,
)


class TestCleanCurrencyString:
    @pytest.mark.parametrize(
        "value, expected",
        [
            ("$1,234.56", 1234.56),
            ("1234.56", 1234.56),
            ("$0.00", 0.0),
            ("-$50.00", -50.0),
            ("1,000,000", 1000000.0),
        ],
    )
    def test_valid(self, value, expected):
        assert clean_currency_string(value) == expected

    @pytest.mark.parametrize("value", ["", "nan", "NaN", None])
    def test_blank_and_null_becomes_nan(self, value):
        assert np.isnan(clean_currency_string(value))

    def test_unparseable_becomes_nan(self):
        assert np.isnan(clean_currency_string("not a number"))


class TestCleanPercentAsFraction:
    @pytest.mark.parametrize(
        "value, expected",
        [
            ("12.5%", 0.125),
            ("100%", 1.0),
            ("0%", 0.0),
            ("0.0168", 0.000168),  # no % sign, still divided by 100 (quirk)
        ],
    )
    def test_valid(self, value, expected):
        assert clean_percent_as_fraction(value) == pytest.approx(expected)

    @pytest.mark.parametrize("value", ["", "nan", None])
    def test_blank_and_null_becomes_nan(self, value):
        assert np.isnan(clean_percent_as_fraction(value))

    def test_unparseable_becomes_nan(self):
        assert np.isnan(clean_percent_as_fraction("n/a"))


class TestCleanNumericString:
    @pytest.mark.parametrize(
        "value, expected",
        [
            ("$1,234.56", 1234.56),
            ("92%", 92.0),
            ("Waste*", np.nan),
            ("1,234*", 1234.0),
            ("500", 500.0),
        ],
    )
    def test_valid(self, value, expected):
        result = clean_numeric_string(value)
        if np.isnan(expected):
            assert np.isnan(result)
        else:
            assert result == expected

    def test_null_becomes_nan(self):
        assert np.isnan(clean_numeric_string(None))


class TestFilterSmgScoreRows:
    def test_filters_to_scores_only(self):
        df = pd.DataFrame(
            {
                "metric_name": ["Overall Satisfaction", "Overall Satisfaction"],
                "value_type": ["Scores", "n"],
                "value_num": [93.8, 48],
            }
        )
        result = filter_smg_score_rows(df)
        assert len(result) == 1
        assert result.iloc[0]["value_type"] == "Scores"
        assert result.iloc[0]["value_num"] == 93.8

    def test_missing_value_type_column_returns_unchanged(self):
        df = pd.DataFrame({"metric_name": ["OSAT"], "value_num": [93.8]})
        result = filter_smg_score_rows(df)
        pd.testing.assert_frame_equal(result, df)

    def test_no_score_rows_returns_empty(self):
        df = pd.DataFrame({"value_type": ["n", "n"], "value_num": [10, 20]})
        result = filter_smg_score_rows(df)
        assert result.empty

    def test_does_not_mutate_input(self):
        df = pd.DataFrame({"value_type": ["Scores", "n"], "value_num": [1, 2]})
        original = df.copy()
        filter_smg_score_rows(df)
        pd.testing.assert_frame_equal(df, original)
