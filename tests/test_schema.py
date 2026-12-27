import pandas as pd
import pytest

from bakery_pipeline.schema import TABLE_SCHEMAS, validate_schema


class TestValidateSchema:
    @pytest.mark.parametrize("table_name", list(TABLE_SCHEMAS.keys()))
    def test_full_schema_passes(self, table_name):
        df = pd.DataFrame({col: [] for col in TABLE_SCHEMAS[table_name]})
        result = validate_schema(df, table_name)
        assert result.status == "PASS"
        assert result.passed is True

    def test_missing_column_fails(self):
        cols = TABLE_SCHEMAS["weekly_performance"][:-1]  # drop last required column
        df = pd.DataFrame({col: [] for col in cols})
        result = validate_schema(df, "weekly_performance")
        assert result.status == "FAIL"
        assert result.passed is False
        assert TABLE_SCHEMAS["weekly_performance"][-1] in result.details

    def test_extra_columns_still_pass(self):
        cols = TABLE_SCHEMAS["guest_feedback"] + ["some_extra_column"]
        df = pd.DataFrame({col: [] for col in cols})
        result = validate_schema(df, "guest_feedback")
        assert result.status == "PASS"

    def test_table_with_no_contract_passes(self):
        # weekly_discounts / waste_log_raw / smg_comments have no NB02 EXPECTED_SCHEMAS entry.
        for table_name in ["weekly_discounts", "waste_log_raw", "smg_comments"]:
            result = validate_schema(pd.DataFrame({"anything": [1]}), table_name)
            assert result.status == "PASS"
            assert "no schema contract" in result.message
