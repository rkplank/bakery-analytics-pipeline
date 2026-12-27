import pandas as pd
import pytest

from bakery_pipeline.quality import (
    check_coverage,
    check_duplicate_keys,
    check_fiscal_year_week_format,
    check_location_id_format,
    check_weekly_performance_ranges,
)


class TestCheckDuplicateKeys:
    def test_no_duplicates_passes(self):
        df = pd.DataFrame({"location_id": ["0101", "0202"], "fiscal_year_week": ["FY2025-FW01"] * 2})
        result = check_duplicate_keys(df, ["location_id", "fiscal_year_week"])
        assert result.status == "PASS"

    def test_duplicates_fail(self):
        df = pd.DataFrame(
            {"location_id": ["0101", "0101"], "fiscal_year_week": ["FY2025-FW01", "FY2025-FW01"]}
        )
        result = check_duplicate_keys(df, ["location_id", "fiscal_year_week"])
        assert result.status == "FAIL"
        assert result.passed is False

    def test_duplicate_rows_differing_outside_key_still_flagged(self):
        # Same key, different net_sales -- still a key violation regardless of other columns.
        df = pd.DataFrame(
            {
                "location_id": ["0101", "0101"],
                "fiscal_year_week": ["FY2025-FW01", "FY2025-FW01"],
                "net_sales": [100, 200],
            }
        )
        result = check_duplicate_keys(df, ["location_id", "fiscal_year_week"])
        assert result.status == "FAIL"

    def test_missing_key_column_fails(self):
        df = pd.DataFrame({"location_id": ["0101"]})
        result = check_duplicate_keys(df, ["location_id", "fiscal_year_week"])
        assert result.status == "FAIL"
        assert "missing" in result.message


class TestCheckLocationIdFormat:
    def test_all_valid_passes(self):
        df = pd.DataFrame({"location_id": ["0101", "0202", "0303", "0404"]})
        assert check_location_id_format(df).status == "PASS"

    @pytest.mark.parametrize("bad_value", ["101", "12345", "abcd", ""])
    def test_malformed_fails(self, bad_value):
        df = pd.DataFrame({"location_id": ["0101", bad_value]})
        result = check_location_id_format(df)
        assert result.status == "FAIL"

    def test_missing_column_fails(self):
        df = pd.DataFrame({"other": [1]})
        result = check_location_id_format(df)
        assert result.status == "FAIL"


class TestCheckFiscalYearWeekFormat:
    def test_all_valid_passes(self):
        df = pd.DataFrame({"fiscal_year_week": ["FY2025-FW01", "FY2026-FW52"]})
        assert check_fiscal_year_week_format(df).status == "PASS"

    def test_nulls_are_ignored(self):
        df = pd.DataFrame({"fiscal_year_week": ["FY2025-FW01", None]})
        assert check_fiscal_year_week_format(df).status == "PASS"

    @pytest.mark.parametrize("bad_value", ["FY25-FW01", "FY2025-W01", "2025-FW01", "FY2025FW01"])
    def test_malformed_fails(self, bad_value):
        df = pd.DataFrame({"fiscal_year_week": ["FY2025-FW01", bad_value]})
        result = check_fiscal_year_week_format(df)
        assert result.status == "FAIL"


class TestCheckCoverage:
    def test_all_locations_present_passes(self):
        df = pd.DataFrame({"location_id": ["0101", "0202", "0303", "0404"]})
        result = check_coverage(df, ["0101", "0202", "0303", "0404"])
        assert result.status == "PASS"

    def test_missing_location_fails(self):
        df = pd.DataFrame({"location_id": ["0101", "0202"]})
        result = check_coverage(df, ["0101", "0202", "0303", "0404"])
        assert result.status == "FAIL"
        assert "0303" in result.details
        assert "0404" in result.details

    def test_empty_dataframe_fails(self):
        df = pd.DataFrame(columns=["location_id"])
        result = check_coverage(df, ["0101"])
        assert result.status == "FAIL"


class TestCheckWeeklyPerformanceRanges:
    def test_within_range_passes(self):
        df = pd.DataFrame(
            {
                "avg_ticket": [25.0],
                "ticket_count": [10],
                "labor_pct": [15.0],
                "splh": [50.0],
                "osat": [90.0],
                "net_sales": [1000.0],
            }
        )
        result = check_weekly_performance_ranges(df)
        assert result.status == "PASS"

    def test_negative_ticket_flagged_as_known_limitation(self):
        df = pd.DataFrame({"avg_ticket": [-5.0], "ticket_count": [1]})
        result = check_weekly_performance_ranges(df)
        assert result.status == "KNOWN_LIMITATION"
        assert result.passed is True  # known limitation still counts as "passed"
        assert "avg_ticket < 0" in result.details

    def test_labor_over_100_percent_flagged(self):
        df = pd.DataFrame({"labor_pct": [150.0]})
        result = check_weekly_performance_ranges(df)
        assert result.status == "KNOWN_LIMITATION"
        assert "labor_pct > 50" in result.details

    def test_osat_outside_0_100_flagged(self):
        df = pd.DataFrame({"osat": [150.0]})
        result = check_weekly_performance_ranges(df)
        assert "osat < 50 or > 100" in result.details

    def test_negative_osat_flagged(self):
        df = pd.DataFrame({"osat": [-10.0]})
        result = check_weekly_performance_ranges(df)
        assert "osat < 50 or > 100" in result.details

    def test_empty_dataframe_passes(self):
        df = pd.DataFrame(columns=["avg_ticket"])
        result = check_weekly_performance_ranges(df)
        assert result.status == "PASS"
