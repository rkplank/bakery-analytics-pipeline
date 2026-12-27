"""QA checks mirrored from NB03_QA.ipynb.

Source: NB03_QA.ipynb Cell 2 (Check 1), Cell 6 (Check 5),
        Cell 3 / NB02_Shared_Refresh.ipynb Cell 8 & 10 (coverage),
        NB03_QA.ipynb Cell 12 (Check 11).
"""
import re
from dataclasses import dataclass, field
from typing import List

import pandas as pd

LOCATION_ID_PATTERN = re.compile(r"^\d{4}$")
FYW_PATTERN = re.compile(r"^FY\d{4}-FW\d{2}$")


@dataclass
class ValidationResult:
    """Structured QA result mirroring NB03's PASS / KNOWN LIMITATION / FAIL semantics."""

    status: str  # "PASS", "KNOWN_LIMITATION", or "FAIL"
    message: str
    details: List = field(default_factory=list)

    @property
    def passed(self) -> bool:
        """True unless status is FAIL (KNOWN_LIMITATION counts as passed)."""
        return self.status != "FAIL"


def check_duplicate_keys(df: pd.DataFrame, key_cols: List[str]) -> ValidationResult:
    """Check a table for duplicate rows on the given key columns.

    Source: NB03_QA.ipynb Cell 2 (CHECK 1: Duplicate join keys).
    """
    missing = [c for c in key_cols if c not in df.columns]
    if missing:
        return ValidationResult("FAIL", f"missing key columns: {missing}", details=missing)
    dup_mask = df.duplicated(subset=key_cols, keep=False)
    if not dup_mask.any():
        return ValidationResult("PASS", f"no duplicates (key: {' + '.join(key_cols)})")
    dup_count = int(dup_mask.sum())
    return ValidationResult(
        "FAIL",
        f"{dup_count} duplicate rows on key: {key_cols}",
        details=df.loc[dup_mask, key_cols].to_dict("records"),
    )


def check_location_id_format(df: pd.DataFrame, column: str = "location_id") -> ValidationResult:
    """Check that every location_id value is a 4-digit string.

    Source: NB03_QA.ipynb Cell 6 (CHECK 5: Key field format validation).
    """
    if column not in df.columns:
        return ValidationResult("FAIL", f"{column} column missing")
    bad = df[~df[column].astype(str).str.match(LOCATION_ID_PATTERN)][column]
    if bad.empty:
        return ValidationResult("PASS", "all values match 4-digit format")
    uniq = sorted(bad.unique().tolist())
    return ValidationResult("FAIL", f"{len(bad)} malformed values: {uniq[:10]}", details=uniq)


def check_fiscal_year_week_format(df: pd.DataFrame, column: str = "fiscal_year_week") -> ValidationResult:
    """Check that every non-null fiscal_year_week matches FY####-FW##.

    Source: NB03_QA.ipynb Cell 6 (CHECK 5: Key field format validation).
    """
    if column not in df.columns:
        return ValidationResult("FAIL", f"{column} column missing")
    non_null = df[column].dropna()
    bad = non_null[~non_null.astype(str).str.match(FYW_PATTERN)]
    if bad.empty:
        return ValidationResult("PASS", "all non-null values match FY####-FW## format")
    uniq = sorted(bad.unique().tolist())
    return ValidationResult("FAIL", f"{len(bad)} malformed values: {uniq[:10]}", details=uniq)


def check_coverage(
    df: pd.DataFrame, expected_locations: List[str], location_col: str = "location_id"
) -> ValidationResult:
    """Check that every expected location has at least one row.

    Source: NB03_QA.ipynb Cell 3 (row counts/coverage);
            NB02_Shared_Refresh.ipynb Cell 8 & 10 (coverage report).
    """
    if df.empty:
        return ValidationResult("FAIL", "table is empty")
    if location_col not in df.columns:
        return ValidationResult("FAIL", f"{location_col} column missing")
    found = set(df[location_col].astype(str).unique())
    expected = set(expected_locations)
    missing = expected - found
    if not missing:
        return ValidationResult("PASS", f"all {len(expected)} expected locations present")
    return ValidationResult("FAIL", f"missing locations: {sorted(missing)}", details=sorted(missing))


def check_weekly_performance_ranges(df: pd.DataFrame) -> ValidationResult:
    """Run NB03's range checks against a weekly_performance-shaped table.

    Flags values that are numerically valid but operationally implausible:
    negative/zero/high avg_ticket, labor_pct outside [3, 50], negative splh,
    osat outside [50, 100], negative net_sales. A non-empty result is
    reported as KNOWN_LIMITATION rather than FAIL, matching the source
    notebook's own conclusion that some flagged rows (e.g. an unusually
    low labor_pct) may be real and need follow-up with the Operations
    Manager rather than a pipeline fix.

    Source: NB03_QA.ipynb Cell 12 (CHECK 11: Metric range validation).
    """
    if df.empty:
        return ValidationResult("PASS", "table is empty - nothing to check")

    wp = df.copy()
    for col in ["avg_ticket", "labor_pct", "splh", "net_sales", "osat", "ticket_count"]:
        if col in wp.columns:
            wp[col] = pd.to_numeric(wp[col], errors="coerce")

    checks = []
    if "avg_ticket" in wp.columns:
        checks.append(("avg_ticket < 0", wp["avg_ticket"] < 0))
        if "ticket_count" in wp.columns:
            checks.append(("avg_ticket == 0", (wp["avg_ticket"] == 0) & (wp["ticket_count"] > 0)))
        checks.append(("avg_ticket > 60", wp["avg_ticket"] > 60))
    if "labor_pct" in wp.columns:
        checks.append(("labor_pct > 50", wp["labor_pct"] > 50))
        checks.append(("labor_pct < 3", (wp["labor_pct"] < 3) & (wp["labor_pct"] > 0)))
    if "splh" in wp.columns:
        checks.append(("splh < 0", wp["splh"] < 0))
    if "osat" in wp.columns:
        checks.append(("osat < 50 or > 100", (wp["osat"] < 50) | (wp["osat"] > 100)))
    if "net_sales" in wp.columns:
        checks.append(("net_sales < 0", wp["net_sales"] < 0))

    flagged = {label: int(mask.sum()) for label, mask in checks if mask.any()}
    if not flagged:
        return ValidationResult("PASS", "all metrics within expected ranges")
    total = sum(flagged.values())
    return ValidationResult(
        "KNOWN_LIMITATION",
        f"{total} row(s) flagged across {len(flagged)} rule(s): {flagged}",
        details=flagged,
    )
