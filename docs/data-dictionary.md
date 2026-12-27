# Data Dictionary

Nine standardized tables written to the shared Google Sheets workbook. All weekly tables share the join keys `location_id` (four-digit zero-padded string) and `fiscal_year_week` (`FY####-FW##`). Row counts describe the synthetic files in this repository, not the client's data. FMS is the franchise management system.

Eight tables are included as synthetic CSVs in [`sample_data/`](../sample_data/). `smg_comments` is documented here but has no sample, because the original held verbatim guest text.

## Locations

| `location_id` | Location |
| :--- | :--- |
| 0101 | Store A |
| 0202 | Store B |
| 0303 | Store C |
| 0404 | Store D |

---

## weekly_performance
**Grain:** location × fiscal week · **Rows:** 269 · **Source:** FMS Weekly Sales Analysis + L-10 override
The foundational performance table. Key columns: `net_sales`, `ticket_count`, `avg_ticket`, `actual_hours`, `labor_pct`, `splh`, `osat`, `discounts`, `voids`, `refunds`, `addon_pct`. Net sales use the L-10 figure as authoritative; weeks without L-10 coverage fall back to the FMS figure and are tagged `net_sales_source = "wsa_partial"`.

## weekly_waste
**Grain:** location × fiscal week · **Rows:** 426 · **Source:** L-10 Google Sheet
Weekly KPIs from the Operations Manager's leadership workbook. Key columns: `waste_cost`, `osat`, `addon_pct`, `splh`, `avg_ticket`, `refunds`, `samples_given`, `missed_batches`, `week_start_date`, `source_tab`. Authoritative source for add-on percentage and weekly waste totals. OSAT was normalized from three inconsistent source formats (decimal, whole number, asterisk-annotated string).

## guest_feedback
**Grain:** location × fiscal week · **Rows:** 271 · **Source:** SMG Enhanced Trend Report
Weekly aggregated guest-satisfaction scores across 13 survey dimensions, including `Overall Satisfaction`, `Likelihood to Recommend`, `Likelihood to Return`, `Friendliness of Associates`, `Cleanliness of Bakery`, and `Checkout Experience`. Most reliable source for guest-satisfaction analysis.

## weekly_pmix
**Grain:** location × fiscal week × product · **Rows:** 7,596 · **Source:** FMS Weekly PMix
Item-level product mix. Key columns: `display_name`, `item_quantity`, `item_sales`. Wide multi-year layouts are unpivoted and stacked automatically.

## team_performance
**Grain:** location × fiscal week × team member · **Rows:** 615 · **Source:** FMS Team Member Performance
Individual-level metrics: `add_ons`, `add_on_pct`, `retail_sales`, `retail_sales_pct`, `total_discounts`, `avg_ticket`, and more. **People in the sample are generated and labeled `Team Member NN`.** FY2026 only — historical individual data is not retrievable from FMS.

## kpi_summary
**Grain:** location × fiscal quarter × metric · **Rows:** 320 · **Source:** FMS KPI Result Summary
Franchise scorecard metrics in long format. Key columns: `metric_label`, `metric_key`, `value_num`, `variant` (CY/LY), `fiscal_qtr`, `fiscal_year`. Quarterly grain — has no `fiscal_year_week`; joins on `location_id` only. Filter to `variant = "CY"` and `fiscal_year = "FY2026"` to avoid double-counting current- and last-year rows.

## weekly_discounts
**Grain:** location × fiscal week × program · **Rows:** 3,341 · **Source:** Toast Discount Details (network, split by location)
Discount usage by program. Key columns: `Discount Name`, `discount_count`, `discount_total`. The sample uses 14 invented programs.

## waste_log_raw
**Grain:** individual waste event · **Rows:** 268 · **Source:** NB04 (Claude Vision digitization of paper logs)
The only table written by NB04 and the only one appended to rather than overwritten. Key columns: `date`, `product`, `flavor`, `quantity`, `frosting`, `packaging`, `cost`, `total_cost`, `reason_code` (D/X/B/F/E), `notes`, `needs_review`, `source_file`. Rows that could not be cleanly extracted carry `needs_review = TRUE` rather than being dropped.

## smg_comments
**Grain:** individual guest comment · **Rows:** not included · **Source:** SMG Comment Report
*Documented only; no sample is provided.* Key columns include comment date, unit, survey item, comment text, and location. `fiscal_year_week` is null for all rows (comments are keyed by date, not matched to fiscal weeks in the current pipeline).
