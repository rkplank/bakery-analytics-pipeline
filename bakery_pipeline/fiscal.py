"""Fiscal calendar logic: date -> fiscal year/week, and back.

Source: NB01_Location_Processor.ipynb Cell 5; NB02_Shared_Refresh.ipynb Cell 5
(the two notebooks define byte-identical copies of this anchor table and function).

Known inconsistency, preserved rather than "fixed": NB04_Waste_Log_Processor.ipynb
defines a DIFFERENT anchor table (FISCAL_YEAR_STARTS) with different anchor dates for
the same fiscal years, so waste-log fiscal weeks are computed on a different calendar
than the nine canonical tables. This module reproduces only the NB01/NB02 calendar,
since that is what the sample data's fiscal_year_week values are derived from.
"""
import re
from typing import Optional, Tuple

import numpy as np
import pandas as pd

FISCAL_ANCHORS = {
    2024: pd.Timestamp("2024-01-01"),
    2025: pd.Timestamp("2025-01-06"),
    2026: pd.Timestamp("2026-01-05"),
    2027: pd.Timestamp("2027-01-04"),
}


def date_to_fiscal_year_week(dt) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Convert a date to (fiscal_year, fiscal_week, fiscal_year_week).

    Finds the latest fiscal-year anchor on or before `dt`, then computes the
    1-indexed week number as the number of complete 7-day periods since that
    anchor.

    Args:
        dt: a date/Timestamp-like value (or NaT/None).

    Returns:
        (fiscal_year, fiscal_week, fiscal_year_week), e.g.
        ("FY2025", "FW01", "FY2025-FW01"). (None, None, None) if `dt` is null
        or precedes every known anchor.

    Source: NB01_Location_Processor.ipynb Cell 5 / NB02_Shared_Refresh.ipynb Cell 5.
    """
    if pd.isna(dt):
        return None, None, None
    for fy in sorted(FISCAL_ANCHORS.keys(), reverse=True):
        anchor = FISCAL_ANCHORS[fy]
        if dt >= anchor:
            fw_num = (dt - anchor).days // 7 + 1
            return f"FY{fy}", f"FW{fw_num:02d}", f"FY{fy}-FW{fw_num:02d}"
    return None, None, None


def fiscal_week_num(fw):
    """Parse the numeric week from a fiscal-week label like "FW01".

    Returns NaN (not None/0) for null or malformed input, matching the
    notebook's use of this value directly in numeric sorts/groupbys.

    Source: NB01_Location_Processor.ipynb Cell 5.
    """
    if pd.isna(fw):
        return np.nan
    m = re.match(r"FW(\d{2})$", str(fw).strip().upper())
    return int(m.group(1)) if m else np.nan


def parse_fiscal_year_week(fyw) -> Tuple[Optional[str], Optional[int]]:
    """Parse an existing "FY####-FW##" string back into its components.

    Args:
        fyw: a fiscal_year_week string, or null.

    Returns:
        (fiscal_year, fiscal_week_num), e.g. ("FY2025", 1). (None, None) if
        `fyw` is null or does not match the expected pattern.

    Source: NB02_Shared_Refresh.ipynb Cell 6 (normalize_network_dates).
    """
    if pd.isna(fyw):
        return None, None
    m = re.match(r"(FY\d+)-FW(\d+)", str(fyw))
    if not m:
        return None, None
    return m.group(1), int(m.group(2))
