"""Core transformation and validation logic extracted from the pipeline notebooks.

This package does not run the pipeline -- the four Colab notebooks in
`notebooks/` are the production artifact and do not import this package. It
exists to make the notebooks' central data-quality claims (key normalization,
deduplication, schema contracts, QA checks) independently verifiable with
`pytest`, using pure functions with no I/O, no Google API calls, and no Colab
dependencies.
"""
from .fiscal import (
    FISCAL_ANCHORS,
    date_to_fiscal_year_week,
    fiscal_week_num,
    parse_fiscal_year_week,
)
from .keys import build_location_year_week, normalize_location_id
from .cleaning import (
    clean_currency_string,
    clean_numeric_string,
    clean_percent_as_fraction,
    filter_smg_score_rows,
)
from .dedup import DEFAULT_DEDUP_KEY, TABLE_DEDUP_KEYS, deduplicate_table, get_dedup_key
from .schema import TABLE_SCHEMAS, validate_schema
from .quality import (
    FYW_PATTERN,
    LOCATION_ID_PATTERN,
    ValidationResult,
    check_coverage,
    check_duplicate_keys,
    check_fiscal_year_week_format,
    check_location_id_format,
    check_weekly_performance_ranges,
)

__all__ = [
    "FISCAL_ANCHORS",
    "date_to_fiscal_year_week",
    "fiscal_week_num",
    "parse_fiscal_year_week",
    "normalize_location_id",
    "build_location_year_week",
    "clean_currency_string",
    "clean_percent_as_fraction",
    "clean_numeric_string",
    "filter_smg_score_rows",
    "DEFAULT_DEDUP_KEY",
    "TABLE_DEDUP_KEYS",
    "get_dedup_key",
    "deduplicate_table",
    "TABLE_SCHEMAS",
    "validate_schema",
    "ValidationResult",
    "LOCATION_ID_PATTERN",
    "FYW_PATTERN",
    "check_duplicate_keys",
    "check_location_id_format",
    "check_fiscal_year_week_format",
    "check_coverage",
    "check_weekly_performance_ranges",
]
