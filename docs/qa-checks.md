# Automated QA Checks

NB03 reads the nine tables back from the shared workbook and runs twelve validation checks. It is **read-only** — it can never modify the data it validates. Each check reports one of three outcomes:

- **PASS** — nothing to investigate.
- **KNOWN LIMITATION** — a pre-documented condition reflecting the state of the source data, not a pipeline error.
- **FAIL** — an unexpected condition; the dashboard should not be trusted for decisions until it is resolved.

| # | Check | What it confirms |
| :--- | :--- | :--- |
| 1 | Duplicate join keys | No location-week combination appears more than once in any table. |
| 2 | Row counts & date coverage | Each location has the expected row count with no fiscal weeks missing from the middle of its range. |
| 3 | Store B asymmetry | Store B's known one-row difference in `weekly_performance` matches the documented baseline. |
| 4 | Refund / void / discount coverage | Share of rows with non-blank values — low coverage flags a likely missing upload. |
| 5 | Key field format | Every `location_id` is a four-digit zero-padded string; every `fiscal_year_week` matches `FY####-FW##`. |
| 6 | Toast refund coverage | Toast-level refund data exists for each location. |
| 7 | Waste cost coverage | Flags any location with fewer than 20 rows in `weekly_waste`. |
| 8 | FMS void vs. Toast void | Cross-validates the two independent void sources against each other. |
| 9 | PMix & team grain | Expected extra columns are present; distinct product and employee counts are within reasonable bounds. |
| 10 | KPI summary coverage | Share of `kpi_summary` rows carrying numeric values. |
| 11 | Metric range validation | Flags out-of-range values (negative tickets, labor above 50% or below 3%, OSAT outside 50–100). |
| 12 | Baseline regression | Compares row counts per table and location with a saved snapshot. |

## Why this matters

The checks catch two classes of problem that are otherwise invisible until they reach a decision-maker: **silent input failures** (a missing or misnamed export makes a location's data quietly disappear) and **source-format drift** (a system changes its export layout and previously clean parsing starts producing wrong values). Checks 4, 6, 7, and 10 catch the former; checks 5, 9, 11, and 12 catch the latter. Separating validation into a read-only pass means it can be run any time without risk, and its result is the gate for trusting the dashboard that week.
