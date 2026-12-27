# Testing

`bakery_pipeline/` is a small, importable package containing the pipeline's core
transformation and validation logic, extracted from the four Colab notebooks
in `notebooks/`. It exists so the notebooks' central data-quality claims —
key normalization, deduplication, schema contracts, QA range/coverage checks —
can be verified independently by running `pytest`, without needing Colab,
Google Sheets access, or an Anthropic API key.

The notebooks are the production artifact and do not import this package;
see the [`## Tested core logic`](../README.md#tested-core-logic) section of
the main README for how the two relate.

## Package layout

| Module | Extracted from | Contains |
| :--- | :--- | :--- |
| `fiscal.py` | NB01 Cell 5 / NB02 Cell 5 | date → fiscal year/week, and the reverse parse |
| `keys.py` | NB01 Cell 11, NB02 Cell 6–7 | `location_id` zero-padding, `location_year_week` key construction |
| `cleaning.py` | NB01 Cell 11 & 15, NB02 Cell 5 | currency/percent/numeric string coercion, the SMG "Scores" vs "n" row filter |
| `dedup.py` | NB02 Cell 7 | per-table dedup keys, including `weekly_waste`'s richness-ranked tiebreak |
| `schema.py` | NB02 Cell 9 | the six documented column contracts |
| `quality.py` | NB03 Cells 2, 6, 3, 12 | duplicate-key, format, coverage, and range QA checks (PASS / KNOWN_LIMITATION / FAIL) |

Every public function's docstring has a `Source:` line naming the notebook
cell it was extracted from. Where the notebook has a quirk (e.g.
`clean_percent_as_fraction` dividing by 100), the docstring preserves and
explains it rather than "fixing" it.

## Two test layers

**Unit tests** (`tests/test_fiscal.py`, `test_keys.py`, `test_cleaning.py`,
`test_dedup.py`, `test_schema.py`, `test_quality.py`) run against synthetic
data: happy paths, boundary conditions (fiscal week/year rollover), and
malformed input (bad `location_id` shapes, currency strings with `$`/`,`,
blank/NaN handling, missing schema columns, out-of-range metrics).

**Integration tests** (`tests/test_sample_data.py`, marked
`@pytest.mark.integration`) load the synthetic CSVs from `sample_data/` and
check that they satisfy the pipeline's own contracts: key formats, no
duplicates on each documented key, schema contracts, and metric ranges. They
also check that:

- store names are only Store A to Store D, and employee columns hold only
  generated `Team Member NN` labels;
- waste-log notes come only from the generator's fixed list;
- no other column holds a person-name-shaped value, outside a narrow allowlist;
- product sales add up to store net sales for each week;
- the committed CSVs match what `scripts/generate_sample_data.py` produces.

These tests skip gracefully with a clear message if `sample_data/` is absent.

## Running it

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -r requirements-dev.txt

pytest                        # full suite (unit + integration)
pytest -m "not integration"   # unit tests only, no sample_data/ needed
pytest -m integration         # integration tests only
```
