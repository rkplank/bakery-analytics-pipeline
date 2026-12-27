import pandas as pd
import pytest

from bakery_pipeline.dedup import deduplicate_table, get_dedup_key


class TestGetDedupKey:
    @pytest.mark.parametrize(
        "table_name, expected",
        [
            ("weekly_performance", ["location_id", "fiscal_year_week"]),
            ("weekly_waste", ["location_id", "fiscal_year_week"]),
            ("guest_feedback", ["location_id", "fiscal_year_week"]),
            ("weekly_pmix", ["location_id", "fiscal_year_week", "display_name"]),
            ("team_performance", ["location_id", "fiscal_year_week", "team_member_name"]),
            (
                "kpi_summary",
                ["location_id", "variant", "fiscal_year", "fiscal_qtr", "metric_key"],
            ),
            ("weekly_discounts", ["location_id", "fiscal_year_week", "Discount Name"]),
            ("some_unknown_table", ["location_id", "fiscal_year_week"]),
        ],
    )
    def test_key_for_table(self, table_name, expected):
        assert get_dedup_key(table_name) == expected


class TestDeduplicateTable:
    def test_default_key_drops_duplicate_rows(self):
        df = pd.DataFrame(
            {
                "location_id": ["0101", "0101", "0202"],
                "fiscal_year_week": ["FY2025-FW01", "FY2025-FW01", "FY2025-FW01"],
                "fiscal_year": ["FY2025", "FY2025", "FY2025"],
                "net_sales": [100, 999, 200],
            }
        )
        result = deduplicate_table(df, "weekly_performance")
        assert len(result) == 2
        assert sorted(result["location_id"].tolist()) == ["0101", "0202"]

    def test_more_recent_fiscal_year_wins_on_overlap(self):
        df = pd.DataFrame(
            {
                "location_id": ["0101", "0101"],
                "fiscal_year_week": ["FY2025-FW01", "FY2025-FW01"],
                "fiscal_year": ["FY2024", "FY2025"],
                "net_sales": [111, 222],
            }
        )
        result = deduplicate_table(df, "weekly_performance")
        assert len(result) == 1
        assert result.iloc[0]["fiscal_year"] == "FY2025"
        assert result.iloc[0]["net_sales"] == 222

    def test_weekly_pmix_keeps_distinct_products_same_week(self):
        df = pd.DataFrame(
            {
                "location_id": ["0101", "0101"],
                "fiscal_year_week": ["FY2025-FW01", "FY2025-FW01"],
                "display_name": ["Mini Cake", "Cake"],
                "item_sales": [10, 20],
            }
        )
        result = deduplicate_table(df, "weekly_pmix")
        assert len(result) == 2  # different products, not duplicates

    def test_team_performance_keeps_distinct_employees_same_week(self):
        df = pd.DataFrame(
            {
                "location_id": ["0101", "0101"],
                "fiscal_year_week": ["FY2025-FW01", "FY2025-FW01"],
                "team_member_name": ["Team Member 01", "Team Member 02"],
                "net_sales": [10, 20],
            }
        )
        result = deduplicate_table(df, "team_performance")
        assert len(result) == 2

    def test_empty_dataframe_returned_unchanged(self):
        df = pd.DataFrame(columns=["location_id", "fiscal_year_week"])
        result = deduplicate_table(df, "weekly_performance")
        assert result.empty

    def test_missing_key_columns_returned_unchanged(self):
        df = pd.DataFrame({"some_other_col": [1, 2, 3]})
        result = deduplicate_table(df, "weekly_performance")
        assert len(result) == 3

    def test_weekly_waste_prefers_row_with_non_null_waste_cost(self):
        df = pd.DataFrame(
            {
                "location_id": ["0101", "0101"],
                "fiscal_year_week": ["FY2025-FW01", "FY2025-FW01"],
                "waste_cost": [None, 42.0],
                "waste_flag": ["missing", "normal"],
                "waste_goal": [None, None],
                "week_start_date": ["2025-01-06", "2025-01-06"],
            }
        )
        result = deduplicate_table(df, "weekly_waste")
        assert len(result) == 1
        assert result.iloc[0]["waste_cost"] == 42.0

    def test_weekly_waste_prefers_normal_flag_over_outlier_when_both_have_cost(self):
        df = pd.DataFrame(
            {
                "location_id": ["0101", "0101"],
                "fiscal_year_week": ["FY2025-FW01", "FY2025-FW01"],
                "waste_cost": [999.0, 50.0],
                "waste_flag": ["outlier", "normal"],
                "waste_goal": [None, None],
                "week_start_date": ["2025-01-06", "2025-01-06"],
            }
        )
        result = deduplicate_table(df, "weekly_waste")
        assert len(result) == 1
        assert result.iloc[0]["waste_flag"] == "normal"
