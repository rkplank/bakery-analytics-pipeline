"""Column-contract schema validation for the canonical tables.

Source: NB02_Shared_Refresh.ipynb Cell 9 (SCHEMA VALIDATION / EXPECTED_SCHEMAS).

Only the six tables the notebook defines a contract for are included here.
weekly_discounts, waste_log_raw, and smg_comments have no EXPECTED_SCHEMAS
entry in NB02 and are not validated by this module -- that gap is faithfully
preserved rather than filled in.
"""
from typing import Dict, List

import pandas as pd

from .quality import ValidationResult

TABLE_SCHEMAS: Dict[str, List[str]] = {
    "weekly_performance": [
        "location_id", "location_name", "fiscal_year", "fiscal_week",
        "fiscal_week_num", "fiscal_year_week", "net_sales", "ticket_count",
        "avg_ticket", "actual_hours", "labor_pct", "splh", "osat",
        "discounts", "voids", "refunds", "addon_sales", "location_year_week",
    ],
    "weekly_waste": [
        "location_id", "location_name", "fiscal_year", "fiscal_week",
        "fiscal_week_num", "fiscal_year_week", "waste_cost", "waste_flag",
        "location_year_week",
    ],
    "guest_feedback": [
        "location_id", "location_name", "fiscal_year", "fiscal_week",
        "fiscal_week_num", "fiscal_year_week", "Overall Satisfaction",
        "Likelihood to Recommend", "location_year_week",
    ],
    "weekly_pmix": [
        "location_id", "fiscal_year_week", "display_name",
        "item_quantity", "item_sales", "location_name",
    ],
    "team_performance": [
        "location_id", "fiscal_year_week", "team_member_name",
        "net_sales", "avg_ticket", "ticket_count", "location_name",
    ],
    "kpi_summary": [
        "location_id", "location_name", "metric_label", "metric_key",
        "value_num", "variant", "fiscal_year", "fiscal_qtr",
    ],
}


def validate_schema(df: pd.DataFrame, table_name: str) -> ValidationResult:
    """Check that `df` has every column NB02 expects for `table_name`.

    Args:
        df: the table to check.
        table_name: a key in TABLE_SCHEMAS. Tables with no defined contract
            (weekly_discounts, waste_log_raw, smg_comments) return PASS with
            a message noting no contract exists, matching NB02's own
            behavior of only checking tables it has an EXPECTED_SCHEMAS
            entry for.

    Source: NB02_Shared_Refresh.ipynb Cell 9.
    """
    if table_name not in TABLE_SCHEMAS:
        return ValidationResult(
            "PASS", f"{table_name}: no schema contract defined (not checked by NB02 either)"
        )
    expected = TABLE_SCHEMAS[table_name]
    actual = set(df.columns)
    missing = [c for c in expected if c not in actual]
    if missing:
        return ValidationResult("FAIL", f"{table_name}: missing columns {missing}", details=missing)
    return ValidationResult("PASS", f"{table_name}: all {len(expected)} required columns present")
