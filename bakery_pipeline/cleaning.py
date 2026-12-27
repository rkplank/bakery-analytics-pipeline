"""Numeric/currency/percent coercion, and the SMG score-row filter.

Source: NB01_Location_Processor.ipynb Cell 11 (TeamMemberPerformance parser)
        and Cell 15 (guest_feedback build);
        NB02_Shared_Refresh.ipynb Cell 5 (clean_numeric).
"""
import re

import numpy as np
import pandas as pd


def clean_currency_string(value) -> float:
    """Strip $ and , from a currency string and coerce to float.

    Blank / "nan" / null become NaN (not 0), matching the notebook's
    `.replace({"nan": None, "": None})` step before `pd.to_numeric`.

    Source: NB01_Location_Processor.ipynb Cell 11 (currency_cols cleaning).
    """
    if pd.isna(value):
        return np.nan
    s = str(value).strip()
    if s == "" or s.lower() == "nan":
        return np.nan
    s = re.sub(r"[\$,]", "", s)
    return pd.to_numeric(s, errors="coerce")


def clean_percent_as_fraction(value) -> float:
    """Strip a trailing % and divide by 100, returning a 0-1 fraction.

    QUIRK preserved from the source notebook: this divides by 100, so
    "12.5%" becomes 0.125, not 12.5. This convention is specific to the FMS
    TeamMemberPerformance percent columns (add_on_pct, retail_sales_pct,
    total_discounts_pct) in `team_performance` -- it is NOT the convention
    used by the percent-like columns in `weekly_performance` (e.g.
    labor_pct), which stay as 0-100 values elsewhere in the pipeline.
    Callers must know which convention their column uses.

    Source: NB01_Location_Processor.ipynb Cell 11 (pct_cols cleaning).
    """
    if pd.isna(value):
        return np.nan
    s = str(value).strip()
    if s == "" or s.lower() == "nan":
        return np.nan
    num = pd.to_numeric(s.replace("%", ""), errors="coerce")
    return num / 100 if pd.notna(num) else np.nan


def clean_numeric_string(value) -> float:
    """General-purpose numeric coercion: strips $, %, comma, and asterisk.

    Used for L-10 sheet values, which are annotated inconsistently
    (e.g. "Waste*", "$1,234.56", "92%").

    Source: NB02_Shared_Refresh.ipynb Cell 5 (clean_numeric).
    """
    if pd.isna(value):
        return np.nan
    s = (
        str(value).strip()
        .replace("$", "")
        .replace("%", "")
        .replace(",", "")
        .replace("*", "")
    )
    return pd.to_numeric(s, errors="coerce")


def filter_smg_score_rows(df: pd.DataFrame, value_type_col: str = "value_type") -> pd.DataFrame:
    """Filter an SMG Enhanced Trend long-format table to score rows only.

    The SMG Enhanced Trend export has two rows per metric per week:
    value_type == "Scores" (the percentage) and value_type == "n" (the
    survey respondent count). Pivoting without this filter averages scores
    together with respondent counts, producing OSAT figures in the 50-65
    range instead of the correct 80-95 range -- this is the exact bug the
    source notebook's own sanity check caught before this filter was added.

    Args:
        df: long-format DataFrame with a `value_type_col` column.
        value_type_col: name of the column holding "Scores" / "n".

    Returns:
        The subset of rows where value_type_col == "Scores". Returns `df`
        unchanged if `value_type_col` is not present (legacy behavior).

    Source: NB01_Location_Processor.ipynb Cell 15.
    """
    if value_type_col not in df.columns:
        return df
    return df[df[value_type_col] == "Scores"].copy()
