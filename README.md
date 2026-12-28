# Bakery Analytics Pipeline

**A Python pipeline that combines five disconnected retail systems into nine standardized tables behind a five-page dashboard, built for a four-location bakery franchise.**

![Executive overview charts drawn from synthetic data](docs/images/dashboard-executive-overview.png)
*Executive overview, recreated from **synthetic data**. This is not the client's dashboard or its figures.*

![Python](https://img.shields.io/badge/Python-3.10+-blue) ![Platform](https://img.shields.io/badge/Platform-Google%20Colab-orange) ![Data](https://img.shields.io/badge/Data-synthetic-purple) ![License](https://img.shields.io/badge/License-MIT-green)

Built for a four-location bakery franchise as a University of Michigan NOBE student consulting engagement (January to April 2026). The client's sales, labor, waste, and guest data sat in five separate systems, so leadership had no single view across stores. This pipeline gave them one.

> **What is real here and what isn't.** The pipeline code is the code I wrote for the engagement, with the client's name, stores, and identifiers replaced and saved outputs cleared. All data and charts are synthetic. The work predates this repository: it was built and run in Google Colab, then published here as a cleaned import, so the commit history does not show how it was developed.

## Results from the original engagement

These counts describe the client project, not the files in this repository:

- About **29,700 rows** across nine tables, from five source systems and four stores
- **295 handwritten waste-log entries** digitized with the Claude Vision API, with 48 flagged for human review
- A five-page dashboard in Looker Studio (now called Data Studio) and a maintenance guide, handed over to the client

## What it does

The pipeline reads raw exports, cleans them, settles conflicts between systems, and writes nine tables to a shared Google Sheets workbook that feeds the dashboard. A separate notebook reads handwritten waste logs. A QA notebook then runs twelve checks before anyone relies on the numbers.

```mermaid
flowchart LR
    subgraph SRC["5 source systems"]
        FMS["FMS<br/>franchise mgmt system"]
        TOAST["Toast POS"]
        SMG["SMG<br/>guest surveys"]
        L10["L-10 Sheet<br/>weekly waste"]
        LOGS["paper waste logs"]
    end

    subgraph PIPE["Python pipeline (Colab)"]
        NB1["NB01 — Location Processor<br/>clean · standardize · per-location"]
        NB2["NB02 — Shared Refresh<br/>merge · dedupe · schema-validate"]
        NB4["NB04 — Waste Log Processor<br/>Claude Vision OCR"]
    end

    NB3["NB03 — Automated QA<br/>12 validation checks"]
    TABLES[("9 standardized tables")]
    DASH["5-page Data Studio<br/>dashboard"]

    FMS --> NB1
    TOAST --> NB1
    SMG --> NB1
    NB1 --> NB2
    L10 --> NB2
    LOGS --> NB4 --> TABLES
    NB2 --> TABLES
    TABLES --> NB3
    TABLES --> DASH
```

## The pipeline

| Notebook | Role | Highlights |
| :--- | :--- | :--- |
| **NB01 — Location Processor** | Cleans one store's raw exports into canonical CSVs. | Sorts files by name and quarantines any it can't recognize; handles UTF-16 exports; unpivots day-of-week layouts; maps old and new export formats to one schema. |
| **NB02 — Shared Refresh** | Merges all four stores into the shared tables. | Pulls a live Google Sheet by API; standardizes join keys; deduplicates on each table's own key; checks six core tables against a schema. |
| **NB03 — QA** | Checks what NB02 wrote, without changing it. | Twelve checks covering duplicates, coverage, key format, value ranges, voids across two systems, and row-count drift. |
| **NB04 — Waste Log Processor** | Turns handwritten waste logs into rows. | Reads forms with the **Claude Vision API**, assigns fiscal weeks, and flags rows whose date it cannot resolve. |

More detail: [architecture](docs/architecture.md), [QA checks](docs/qa-checks.md), [data dictionary](docs/data-dictionary.md).

## Tested core logic

`bakery_pipeline/` is an importable package holding the notebooks' core logic: fiscal calendar, key normalization, deduplication, schema contracts, and QA checks. I extracted it after the engagement so the logic can be tested without Colab or any API access. The notebooks do not import it.

**138 tests pass:** 113 unit tests, plus 25 integration tests that run against the synthetic tables.

```bash
pip install -r requirements-dev.txt
pytest
```

See [testing](docs/testing.md) for what each layer covers.

## Sample tables (synthetic)

| Table | One row per | Synthetic rows |
| :--- | :--- | ---: |
| `weekly_performance` | location × fiscal week | 269 |
| `weekly_waste` | location × fiscal week | 426 |
| `guest_feedback` | location × fiscal week | 271 |
| `weekly_pmix` | location × fiscal week × product | 7,596 |
| `team_performance` | location × fiscal week × team member | 615 |
| `kpi_summary` | location × fiscal quarter × metric | 320 |
| `weekly_discounts` | location × fiscal week × program | 3,341 |
| `waste_log_raw` | individual waste event | 268 |

The ninth table, `smg_comments`, is documented but not included because the original held guests' own words.

```bash
python scripts/generate_sample_data.py   # rebuild the CSVs
python scripts/render_dashboard.py       # redraw the charts
```

## Dashboard

The client's dashboard has five pages: Executive Overview, Sales and Revenue, Waste and Quality, Guest Experience, and Team Performance. These charts recreate parts of it in matplotlib from the synthetic tables.

![Product mix and discount charts drawn from synthetic data](docs/images/dashboard-products-discounts.png)
*Product mix and discounts (synthetic data).*

![Guest satisfaction charts drawn from synthetic data](docs/images/dashboard-guest-experience.png)
*Guest satisfaction by store (synthetic data). The line chart is a six-week average.*

## Tech stack

Python (pandas, NumPy) · Google Sheets API (gspread, google-auth) · Claude Vision API · PyMuPDF · pytest · matplotlib · Google Colab · Data Studio

## Repository structure

```
├── notebooks/         # the four pipeline notebooks (NB01 → NB02 → NB03; NB04 as needed)
├── bakery_pipeline/   # core logic extracted from the notebooks, importable and tested
├── tests/             # pytest suite
├── scripts/           # synthetic data generator and chart renderer
├── sample_data/       # eight synthetic tables
└── docs/              # architecture, data dictionary, QA checks, testing
```

## Running the notebooks

The notebooks need Google Colab and a Drive folder of raw exports, which are not included. Set `LOCATION_ID` in NB01, the workbook name and sheet URL in NB02, `WORKBOOK_URL` in NB03, and `SHARED_SHEET_ID` in NB04. The Claude API key is read from Colab Secrets and never stored in a notebook.

The tests, data generator, and charts run anywhere with Python.

## Who did what

**My work:** I was project manager for the five-person team and wrote all four pipeline notebooks. I led the dashboard build, connecting the data, planning each page, and building the Executive Overview page myself. I also wrote the final report and maintenance guide and ran the client handoff.

**My teammates:** The other four members each owned one of the remaining dashboard pages and helped extract data from the source systems. The final analysis was shared across the team.

**Added later for this repository:** the tested package, the synthetic data, and the recreated charts, prepared with AI assistance.

## License

Code is released under the [MIT License](LICENSE).
