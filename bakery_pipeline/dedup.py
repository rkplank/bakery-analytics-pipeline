"""Deduplication keys and logic for the nine canonical tables.

Source: NB02_Shared_Refresh.ipynb Cell 7 (APPLY YEAR-SAFE JOIN KEYS + DEDUP);
        NB03_QA.ipynb Cell 1 (TABLE_DEDUP_KEYS).
"""
from typing import List

import pandas as pd

DEFAULT_DEDUP_KEY = ["location_id", "fiscal_year_week"]

# Tables whose grain is NOT (location_id, fiscal_year_week). Any table not
# listed here uses DEFAULT_DEDUP_KEY (weekly_performance, weekly_waste,
# guest_feedback).
TABLE_DEDUP_KEYS = {
    "weekly_pmix": ["location_id", "fiscal_year_week", "display_name"],
    "team_performance": ["location_id", "fiscal_year_week", "team_member_name"],
    "kpi_summary": ["location_id", "variant", "fiscal_year", "fiscal_qtr", "metric_key"],
    "weekly_discounts": ["location_id", "fiscal_year_week", "Discount Name"],
}

_WASTE_FLAG_RANK = {"normal": 0, "outlier": 1, "missing": 2}


def get_dedup_key(table_name: str) -> List[str]:
    """Return the documented unique key columns for a canonical table.

    Source: NB02_Shared_Refresh.ipynb Cell 7; NB03_QA.ipynb Cell 1.
    """
    return TABLE_DEDUP_KEYS.get(table_name, DEFAULT_DEDUP_KEY)


def deduplicate_table(df: pd.DataFrame, table_name: str) -> pd.DataFrame:
    """Deduplicate a canonical table on its documented unique key.

    For `weekly_waste`, uses the notebook's richness-ranked tiebreak (prefers
    the row with a non-null waste_cost, then the "normal" flag over
    "outlier"/"missing", then a non-null waste_goal, then the latest
    week_start_date) instead of a plain "keep first". Every other table
    sorts by fiscal_year/fiscal_year_week descending -- so the most recent
    fiscal year wins when two years' data overlap on the same key -- then
    keeps the first row per key.

    Args:
        df: the table to deduplicate.
        table_name: one of the nine canonical table names.

    Returns:
        A deduplicated copy of `df`. Returns `df` unchanged if it is empty or
        if none of the key columns for `table_name` are present.

    Source: NB02_Shared_Refresh.ipynb Cell 7.
    """
    if df.empty:
        return df
    key_cols = [c for c in get_dedup_key(table_name) if c in df.columns]
    if not key_cols:
        return df

    if table_name == "weekly_waste":
        return _deduplicate_weekly_waste(df, key_cols)

    sort_cols = [c for c in ["fiscal_year", "fiscal_year_week"] if c in df.columns]
    result = df.sort_values(sort_cols, ascending=False) if sort_cols else df
    return result.drop_duplicates(subset=key_cols, keep="first").reset_index(drop=True)


def _deduplicate_weekly_waste(df: pd.DataFrame, key_cols: List[str]) -> pd.DataFrame:
    """Source: NB02_Shared_Refresh.ipynb Cell 7 (weekly_waste branch)."""
    ranked = df.copy()
    ranked["_has_cost"] = (
        ranked["waste_cost"].notna().astype(int) * -1 if "waste_cost" in ranked.columns else 0
    )
    ranked["_flag_rank"] = (
        ranked["waste_flag"].map(_WASTE_FLAG_RANK).fillna(3) if "waste_flag" in ranked.columns else 3
    )
    ranked["_has_goal"] = (
        ranked["waste_goal"].notna().astype(int) * -1 if "waste_goal" in ranked.columns else 0
    )
    ranked["_week_start"] = pd.to_datetime(
        ranked["week_start_date"] if "week_start_date" in ranked.columns else pd.Series(dtype=str),
        errors="coerce",
    ).fillna(pd.Timestamp.min)

    return (
        ranked.sort_values([*key_cols, "_has_cost", "_flag_rank", "_has_goal", "_week_start"])
        .drop_duplicates(subset=key_cols, keep="first")
        .drop(columns=["_has_cost", "_flag_rank", "_has_goal", "_week_start"])
        .reset_index(drop=True)
    )
