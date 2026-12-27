"""Integration tests against the synthetic sample_data/ CSVs.

They check that the shipped tables satisfy the pipeline's own contracts (key
format, dedup keys, schema, ranges), contain only synthetic identities, agree
with each other, and match what scripts/generate_sample_data.py produces.

All tests here are marked `integration` and skip gracefully if sample_data/
is not present.
"""
import io
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

from bakery_pipeline.dedup import get_dedup_key
from bakery_pipeline.keys import normalize_location_id
from bakery_pipeline.quality import (
    LOCATION_ID_PATTERN,
    check_duplicate_keys,
    check_weekly_performance_ranges,
)
from bakery_pipeline.schema import TABLE_SCHEMAS, validate_schema

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import generate_sample_data as generator  # noqa: E402

pytestmark = pytest.mark.integration

SAMPLE_DATA_DIR = Path(__file__).resolve().parent.parent / "sample_data"

TABLE_FILES = {
    "weekly_performance": "weekly_performance.csv",
    "weekly_waste": "weekly_waste.csv",
    "guest_feedback": "guest_feedback.csv",
    "weekly_pmix": "weekly_pmix.csv",
    "team_performance": "team_performance.csv",
    "kpi_summary": "kpi_summary.csv",
    "weekly_discounts": "weekly_discounts.csv",
    "waste_log_raw": "waste_log_raw.csv",
}

FYW_FULL_PATTERN = re.compile(r"^FY\d{4}-FW\d{2}$")
TEAM_MEMBER_ALLOWLIST = re.compile(r"^Team Member (\d{2}|UNKNOWN)( emp-\d{2})?$")

# Person-name pattern: catches "First Last", plus internal-capital surnames
# (McDonald, MacLeod), apostrophe surnames (O'Brien, D'Angelo), and hyphenated
# names (Smith-Jones), which a plain "Xxxx Yyyy" pattern misses.
_NAME_WORD = (
    r"(?:[A-Z][a-z]{1,15}(?:['’][A-Z][a-z]{1,15})?"  # Smith, O'Brien-suffix-style
    r"|[A-Z]['’][A-Z][a-z]{1,15}"  # O'Brien, D'Angelo (bare initial + apostrophe)
    r"|[A-Z][a-z]{0,15}[A-Z][a-z]{1,15})"  # McDonald, MacLeod (internal capital)
    r"(?:-[A-Z][a-z]{1,15})?"  # optional hyphenated suffix
)
HARDENED_NAME_PATTERN = re.compile(rf"\b{_NAME_WORD}\s+{_NAME_WORD}\b")

# Columns whose generated values can look like "First Last" (product and program
# names, metric labels). A deliberate, narrow, per-column allowlist, so a
# name-shaped value in any OTHER column still fails loudly.
KNOWN_SAFE_NAME_LIKE_COLUMNS = {
    ("kpi_summary.csv", "metric_label"),
    ("team_performance.csv", "Row Type"),
    ("weekly_discounts.csv", "Discount Name"),
    ("weekly_pmix.csv", "display_name"),
}


def _require_sample_data():
    if not SAMPLE_DATA_DIR.exists():
        pytest.skip(f"sample_data/ not found at {SAMPLE_DATA_DIR} -- skipping integration tests")


@pytest.fixture(scope="module")
def tables():
    _require_sample_data()
    loaded = {}
    for name, filename in TABLE_FILES.items():
        path = SAMPLE_DATA_DIR / filename
        if path.exists():
            loaded[name] = pd.read_csv(path, dtype=str, keep_default_na=True)
    return loaded


@pytest.fixture(scope="module")
def all_csv_files():
    _require_sample_data()
    return sorted(SAMPLE_DATA_DIR.glob("*.csv"))


class TestLocationIdNormalization:
    def test_every_location_id_normalizes_to_four_digits(self, tables):
        for table_name, df in tables.items():
            if "location_id" not in df.columns:
                continue
            normalized = normalize_location_id(df["location_id"])
            bad = normalized[~normalized.str.match(LOCATION_ID_PATTERN)]
            assert bad.empty, f"{table_name}: non-4-digit location_id after normalization: {bad.unique().tolist()}"

    def test_normalized_location_ids_are_the_four_known_locations(self, tables):
        expected = {"0101", "0202", "0303", "0404"}
        for table_name, df in tables.items():
            if "location_id" not in df.columns:
                continue
            normalized = set(normalize_location_id(df["location_id"]).unique())
            assert normalized <= expected, f"{table_name}: unexpected location_id(s): {normalized - expected}"


class TestFiscalYearWeekFormat:
    def test_every_non_null_value_matches_pattern(self, tables):
        for table_name, df in tables.items():
            if "fiscal_year_week" not in df.columns:
                continue
            non_null = df["fiscal_year_week"].dropna()
            non_null = non_null[non_null.str.strip() != ""]
            bad = non_null[~non_null.str.match(FYW_FULL_PATTERN)]
            assert bad.empty, f"{table_name}: malformed fiscal_year_week values: {bad.unique().tolist()[:10]}"



# waste_log_raw is written by NB04_Waste_Log_Processor.ipynb, which never
# deduplicates it (its grain is "individual waste event" -- many rows can
# legitimately share a location + fiscal week). Neither NB02 nor NB03 manage
# this table's dedup/QA at all, so it has no documented unique key and is
# excluded here rather than tested against the wrong (2-column) key.
TABLES_WITH_DOCUMENTED_DEDUP_KEY = [t for t in TABLE_FILES if t != "waste_log_raw"]


class TestNoDuplicateKeys:
    @pytest.mark.parametrize("table_name", TABLES_WITH_DOCUMENTED_DEDUP_KEY)
    def test_no_duplicates_on_documented_key(self, tables, table_name):
        if table_name not in tables:
            pytest.skip(f"{table_name}.csv not present in sample_data/")
        df = tables[table_name].copy()
        if "location_id" in df.columns:
            df["location_id"] = normalize_location_id(df["location_id"])
        key_cols = [c for c in get_dedup_key(table_name) if c in df.columns]
        if not key_cols:
            pytest.skip(f"{table_name}: no documented dedup key columns present")
        result = check_duplicate_keys(df, key_cols)
        assert result.status == "PASS", result.message

    def test_waste_log_raw_has_no_documented_key(self):
        """waste_log_raw is intentionally excluded above; document why here
        so the exclusion is a visible, tested fact rather than a silent gap.
        """
        assert "waste_log_raw" not in TABLES_WITH_DOCUMENTED_DEDUP_KEY


class TestSchemaContracts:
    @pytest.mark.parametrize("table_name", list(TABLE_SCHEMAS.keys()))
    def test_table_matches_its_contract(self, tables, table_name):
        if table_name not in tables:
            pytest.skip(f"{table_name}.csv not present in sample_data/")
        result = validate_schema(tables[table_name], table_name)
        assert result.status == "PASS", result.message


class TestRangeValidation:
    def test_weekly_performance_ranges(self, tables):
        if "weekly_performance" not in tables:
            pytest.skip("weekly_performance.csv not present in sample_data/")
        result = check_weekly_performance_ranges(tables["weekly_performance"])
        # KNOWN_LIMITATION is acceptable: the generator plants a few implausible
        # values so the range checks have something to flag. FAIL is not.
        assert result.passed, result.message
        assert result.status in ("PASS", "KNOWN_LIMITATION")


class TestTeamPerformanceIdentities:
    """Employee columns may only hold generated Team Member NN labels."""

    def test_team_member_name_contains_only_pseudonyms(self, tables):
        if "team_performance" not in tables:
            pytest.skip("team_performance.csv not present in sample_data/")
        values = tables["team_performance"]["team_member_name"]
        bad = values[~values.astype(str).str.match(TEAM_MEMBER_ALLOWLIST)]
        assert bad.empty, f"non-pseudonym team_member_name values: {bad.unique().tolist()}"

    def test_all_three_identity_columns_contain_only_pseudonyms(self, tables):
        """Use an allowlist, not a denylist, on every identity-bearing column."""
        if "team_performance" not in tables:
            pytest.skip("team_performance.csv not present in sample_data/")
        df = tables["team_performance"]
        for col in ["team_member_name", "employee_clean", "Unique Employee"]:
            assert col in df.columns, f"expected identity column missing: {col}"
            values = df[col].astype(str)
            bad = values[~values.str.match(TEAM_MEMBER_ALLOWLIST)]
            assert bad.empty, f"{col}: values failing the Team Member allowlist: {bad.unique().tolist()}"


class TestNoPersonNamesAnywhere:
    """An allowlist of known-safe columns beats an ever-more-specific denylist."""

    def test_no_unexpected_name_shaped_values(self, all_csv_files):
        violations = []
        for path in all_csv_files:
            df = pd.read_csv(path, dtype=str, keep_default_na=True)
            for col in df.columns:
                for value in df[col].dropna().unique():
                    if not HARDENED_NAME_PATTERN.search(str(value)):
                        continue
                    if (path.name, col) in KNOWN_SAFE_NAME_LIKE_COLUMNS:
                        continue
                    if TEAM_MEMBER_ALLOWLIST.match(str(value)):
                        continue
                    violations.append((path.name, col, value))
        assert not violations, f"unexpected name-shaped values found: {violations[:20]}"


class TestSyntheticData:
    """The sample data must be generated, generic, and internally consistent."""

    def test_only_generic_store_names(self, tables):
        for table_name, df in tables.items():
            if "location_name" in df.columns:
                assert set(df["location_name"].unique()) == {"Store A", "Store B", "Store C", "Store D"}, table_name

    def test_waste_notes_come_from_the_fixed_vocabulary(self, tables):
        assert set(tables["waste_log_raw"]["notes"].dropna()) <= set(generator.NOTES)

    def test_product_sales_reconcile_to_net_sales(self, tables):
        products = tables["weekly_pmix"].astype({"item_sales": float}).groupby("location_year_week")["item_sales"].sum()
        stores = tables["weekly_waste"].astype({"net_sales": float}).set_index("location_year_week")["net_sales"]
        joined = pd.concat([products, stores], axis=1, join="inner")
        assert len(joined) > 200
        assert (joined["item_sales"] - joined["net_sales"]).abs().max() < 0.05

    def test_committed_csvs_match_the_generator(self, tables):
        for name, fresh in generator.generate().items():
            expected = pd.read_csv(io.StringIO(fresh.to_csv(index=False)))
            pd.testing.assert_frame_equal(pd.read_csv(SAMPLE_DATA_DIR / TABLE_FILES[name]), expected, check_exact=False)
