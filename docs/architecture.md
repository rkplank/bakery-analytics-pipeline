# Architecture

> FMS is the franchise management system. The client is a four-location bakery franchise, and its name and identifiers have been replaced throughout this repository.

The pipeline runs in four Google Colab notebooks against a Google Drive folder of raw exports and a shared Google Sheets workbook. Data flows in four stages: **export → process → refresh → review**.

## Data flow

```mermaid
flowchart TB
    subgraph S1["1 — Export (manual, weekly)"]
        E["Raw exports from FMS, Toast, SMG<br/>dropped into Drive/Incoming/"]
        L["L-10 Google Sheet<br/>(live, updated by Operations Manager)"]
        P["Paper waste logs<br/>(photos / PDFs)"]
    end

    subgraph S2["2 — Process"]
        NB1["NB01 — Location Processor<br/>run once per location (×4)"]
        NB4["NB04 — Waste Log Processor<br/>Claude Vision, run on new logs"]
    end

    subgraph S3["3 — Refresh"]
        NB2["NB02 — Shared Refresh<br/>merge · dedupe · schema-validate · write"]
        WB[("Shared Google Sheets workbook<br/>9 tabs")]
    end

    subgraph S4["4 — Review"]
        NB3["NB03 — QA<br/>12 read-only checks"]
        DASH["Data Studio<br/>5 pages, auto-refresh"]
    end

    E --> NB1 --> NB2 --> WB
    L --> NB2
    P --> NB4 --> WB
    WB --> NB3
    WB --> DASH
```

## Stage detail

**1 — Export.** Raw reports are exported from FMS, Toast, and SMG and dropped into a single `Incoming/` folder in Drive. Files can be named anything: NB01's auto-organizer reads each filename and routes it to the correct location and system folder, quarantining anything it cannot classify so nothing is silently lost. The L-10 sheet is a live source — NB02 reads it directly via the Sheets API, so the Operations Manager's weekly waste entries flow through with no export step.

**2 — Process.** NB01 runs once per location. It reads that location's FMS / Toast / SMG files, cleans and reshapes each into a consistent schema, and writes canonical per-location CSVs. NB04 runs independently whenever new paper logs arrive: it renders each page to an image, sends it to the Claude Vision API for structured extraction, assigns a fiscal week, and appends the result to the waste-log table.

**3 — Refresh.** NB02 discovers the canonical files NB01 produced, stacks all four locations into nine multi-location tables, standardizes join keys (`location_id` zero-padded to four digits; `fiscal_year_week` as `FY####-FW##`), deduplicates each table on its correct unique key, and validates every table against an expected-column contract before writing. It overwrites all nine tabs with the complete history on each run — the tables are always a full rebuild, never an incremental append (except `waste_log_raw`, which NB04 appends to).

**4 — Review.** NB03 reads the workbook back and runs twelve validation checks, each reporting PASS, KNOWN LIMITATION, or FAIL. Data Studio reads the same workbook and refreshes within a few minutes of NB02 completing.

## Key design decisions

- **Idempotent full rebuilds.** Every weekly run reconstructs the complete tables from source, so a bad run is fixed by correcting the source and re-running — there is no fragile incremental state to repair.
- **Reconciliation across conflicting sources.** Several metrics exist in more than one system with different values. The pipeline encodes an explicit authoritative source per metric (for example, net sales from the L-10 sheet rather than the FMS cash-reconciliation figure; refunds from the FMS Sales Analysis Yearly report; add-on percentage from the L-10 sheet). These choices are documented in the data dictionary.
- **Fail-safe file handling.** Unrecognized inputs are quarantined rather than dropped; missing locations are skipped with a warning rather than crashing the run.
- **Separation of validation from production.** NB03 only reads. Validation can never corrupt the data it checks.
