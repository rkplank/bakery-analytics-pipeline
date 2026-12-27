"""location_id normalization and composite-key construction.

Source: pattern repeated throughout NB01_Location_Processor.ipynb (e.g. Cell 11)
and NB02_Shared_Refresh.ipynb (Cell 6, Cell 7 add_year_safe_keys).
"""
from typing import Union

import pandas as pd


def normalize_location_id(value: Union[str, int, pd.Series]) -> Union[str, pd.Series]:
    """Zero-pad a location id to a 4-digit string.

    Accepts a scalar (str/int) or a pandas Series and returns the same shape.
    Handles location ids arriving as int (202), unpadded str ("202"), or
    already-padded str ("0202") -- all three are common across the raw
    exports, since some source systems store location_id as a number.

    Source: NB01_Location_Processor.ipynb Cell 11;
            NB02_Shared_Refresh.ipynb Cell 6, Cell 7 (add_year_safe_keys).
    """
    if isinstance(value, pd.Series):
        return value.astype(str).str.strip().str.zfill(4)
    return str(value).strip().zfill(4)


def build_location_year_week(location_id, fiscal_year_week) -> Union[str, pd.Series]:
    """Build the `location_year_week` composite join key.

    Zero-pads `location_id` and concatenates it with `fiscal_year_week` as
    `"{location_id}_{fiscal_year_week}"`. A null fiscal_year_week becomes an
    empty-string suffix (e.g. "0101_") rather than raising or dropping the
    row, matching the notebook's `.fillna("")` step.

    Args:
        location_id: scalar or Series.
        fiscal_year_week: scalar or Series, same shape as `location_id`.

    Source: NB02_Shared_Refresh.ipynb Cell 7 (add_year_safe_keys).
    """
    if isinstance(location_id, pd.Series):
        padded = normalize_location_id(location_id)
        fyw = fiscal_year_week if isinstance(fiscal_year_week, pd.Series) else pd.Series(fiscal_year_week, index=location_id.index)
        return padded + "_" + fyw.fillna("").astype(str)

    fyw = "" if pd.isna(fiscal_year_week) else str(fiscal_year_week)
    return f"{normalize_location_id(location_id)}_{fyw}"
