import pandas as pd
import pytest

from bakery_pipeline.keys import build_location_year_week, normalize_location_id


class TestNormalizeLocationId:
    @pytest.mark.parametrize(
        "value, expected",
        [
            (202, "0202"),  # int
            ("202", "0202"),  # unpadded str
            ("0202", "0202"),  # already padded
            (" 202 ", "0202"),  # whitespace
            (101, "0101"),
            (99, "0099"),
        ],
    )
    def test_scalar(self, value, expected):
        assert normalize_location_id(value) == expected

    def test_series(self):
        s = pd.Series([202, "0303", " 404 "])
        result = normalize_location_id(s)
        assert result.tolist() == ["0202", "0303", "0404"]

    def test_series_preserves_index(self):
        s = pd.Series([202, 303], index=[10, 20])
        result = normalize_location_id(s)
        assert result.index.tolist() == [10, 20]


class TestBuildLocationYearWeek:
    def test_scalar(self):
        assert build_location_year_week("101", "FY2025-FW01") == "0101_FY2025-FW01"

    def test_scalar_int_location(self):
        assert build_location_year_week(202, "FY2025-FW01") == "0202_FY2025-FW01"

    def test_null_fiscal_year_week_becomes_empty_suffix(self):
        assert build_location_year_week("101", None) == "0101_"
        assert build_location_year_week("101", float("nan")) == "0101_"

    def test_series(self):
        loc = pd.Series(["101", "202"])
        fyw = pd.Series(["FY2025-FW01", "FY2025-FW02"])
        result = build_location_year_week(loc, fyw)
        assert result.tolist() == ["0101_FY2025-FW01", "0202_FY2025-FW02"]

    def test_series_with_null_fyw(self):
        loc = pd.Series(["101", "202"])
        fyw = pd.Series(["FY2025-FW01", None])
        result = build_location_year_week(loc, fyw)
        assert result.tolist() == ["0101_FY2025-FW01", "0202_"]
