import numpy as np
import pandas as pd
import pytest

from bakery_pipeline.fiscal import (
    date_to_fiscal_year_week,
    fiscal_week_num,
    parse_fiscal_year_week,
)


class TestDateToFiscalYearWeek:
    @pytest.mark.parametrize(
        "date_str, expected",
        [
            ("2025-01-06", ("FY2025", "FW01", "FY2025-FW01")),  # exact anchor
            ("2025-01-12", ("FY2025", "FW01", "FY2025-FW01")),  # last day of FW01
            ("2025-01-13", ("FY2025", "FW02", "FY2025-FW02")),  # first day of FW02
            ("2026-01-04", ("FY2025", "FW52", "FY2025-FW52")),  # day before FY2026 anchor
            ("2026-01-05", ("FY2026", "FW01", "FY2026-FW01")),  # FY rollover boundary
            ("2024-01-01", ("FY2024", "FW01", "FY2024-FW01")),  # earliest anchor
        ],
    )
    def test_boundaries(self, date_str, expected):
        assert date_to_fiscal_year_week(pd.Timestamp(date_str)) == expected

    def test_before_earliest_anchor_returns_none(self):
        assert date_to_fiscal_year_week(pd.Timestamp("2023-12-31")) == (None, None, None)

    def test_null_returns_none(self):
        assert date_to_fiscal_year_week(pd.NaT) == (None, None, None)
        assert date_to_fiscal_year_week(None) == (None, None, None)

    def test_picks_latest_anchor_when_multiple_qualify(self):
        # 2027 anchor is 2027-01-04; a date in late 2026 must resolve to FY2026, not FY2025.
        fy, fw, fyw = date_to_fiscal_year_week(pd.Timestamp("2026-12-31"))
        assert fy == "FY2026"


class TestFiscalWeekNum:
    @pytest.mark.parametrize(
        "value, expected",
        [
            ("FW01", 1),
            ("FW52", 52),
            ("fw07", 7),  # lowercase input
            (" FW09 ", 9),  # surrounding whitespace
        ],
    )
    def test_valid(self, value, expected):
        assert fiscal_week_num(value) == expected

    @pytest.mark.parametrize("value", ["FW1", "week1", "FY2025-FW01", "", "FW"])
    def test_malformed_returns_nan(self, value):
        assert np.isnan(fiscal_week_num(value))

    def test_null_returns_nan(self):
        assert np.isnan(fiscal_week_num(None))
        assert np.isnan(fiscal_week_num(np.nan))


class TestParseFiscalYearWeek:
    def test_valid(self):
        assert parse_fiscal_year_week("FY2025-FW01") == ("FY2025", 1)
        assert parse_fiscal_year_week("FY2026-FW52") == ("FY2026", 52)

    def test_malformed_returns_none_none(self):
        assert parse_fiscal_year_week("not-a-week") == (None, None)
        assert parse_fiscal_year_week("FW01") == (None, None)

    def test_null_returns_none_none(self):
        assert parse_fiscal_year_week(None) == (None, None)
        assert parse_fiscal_year_week(np.nan) == (None, None)
