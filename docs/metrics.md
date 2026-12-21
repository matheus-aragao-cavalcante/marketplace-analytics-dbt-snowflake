# Metric Catalog — Kestrelloom Market

All financial metrics are computed from exact integer USD cents (`*_cents`) before rounding to `decimal(18, 2)` USD (`*_usd`). Cancelled orders (failed payment captures) are excluded from all facts and marts.

## Core Marketplace Metrics

| Metric | Semantic Name | Formula | Primary Model | Caveats / Edge Cases |
| --- | --- | --- | --- | --- |
| **Gross Merchandise Value (GMV)** | `gmv` | `SUM(quantity * unit_price_cents) / 100` across non-cancelled order items | `fct_orders`, `mart_marketplace_monthly` | Excludes buyer shipping fees (`shipping_cents`). Includes refunded merchandise prior to deduction. |
| **Platform Fees** | `platform_fees` | `SUM(ROUND(item_gmv_cents * applied_take_rate, 0)) / 100` | `fct_order_items`, `fct_orders` | Uses the `fee_schedule` take rate effective on `order_date` via inclusive date-range join. |
| **Effective Take Rate** | `take_rate` | `SUM(platform_fee_cents) / SUM(gmv_cents)` | `mart_marketplace_monthly`, `mart_category_performance`, MetricFlow | Weighted by category GMV mix and effective schedule dates. |
| **Refunded GMV** | `refunded_gmv` | `SUM(refund_amount_cents) / 100` | `fct_order_items`, `fct_orders` | Attributed to the order's placement month (`order_month`) for cohort-consistent refund rates. |
| **Refund Rate** | `refund_rate` | `SUM(refund_cents) / SUM(gmv_cents)` | `mart_marketplace_monthly`, `mart_category_performance`, MetricFlow | Order-cohort basis; partial item refunds count their exact refunded dollar share. |
| **Net Revenue** | `net_revenue` | `SUM(platform_fee_cents - ROUND(refund_cents * applied_take_rate, 0)) / 100` | `fct_order_items`, `fct_orders`, `mart_marketplace_monthly` | Reverses commission fees proportionally on refunded merchandise; always `>= 0`. |
| **Average Order Value (AOV)** | `avg_order_value` | `SUM(gmv_usd) / COUNT(order_id)` | `mart_marketplace_monthly`, MetricFlow | Excludes shipping charges and cancelled orders. |
| **Active Buyers** | `active_buyers` | `COUNT(DISTINCT buyer_id)` with `>= 1` non-cancelled order | `mart_marketplace_monthly`, MetricFlow | Non-additive across time periods; MetricFlow recomputes via `count_distinct`. |
| **Active Sellers** | — | `COUNT(DISTINCT seller_id)` fulfilling `>= 1` non-cancelled order | `mart_marketplace_monthly` | Monthly active supply count. |
| **Repeat Buyer Rate** | — | `COUNT(DISTINCT buyer_id WHERE buyer_order_number > 1) / COUNT(DISTINCT buyer_id)` | `mart_marketplace_monthly` | Based on chronological non-cancelled order sequence (`fct_orders.is_repeat_order`). |

## Buyer Cohort Metrics (`mart_buyer_cohorts`)

| Metric | Formula | Notes |
| --- | --- | --- |
| **Cohort Size (`cohort_buyers`)** | `COUNT(DISTINCT buyer_id)` whose `first_order_month = cohort_month` | Fixed denominator for the cohort across all offset months. |
| **Retention Rate (`retention_rate`)** | `retained_buyers / cohort_buyers` | Equals `1.0000` at `months_since_first_order = 0`. Zero-filled on months with no repeat orders from that cohort. |
| **Cumulative GMV per Buyer** | `SUM(cohort_gmv_usd OVER months 0..N) / cohort_buyers` | Measures realized gross merchandise LTV curve per acquired buyer. |

## Seller Health Scorecard (`mart_seller_health`)

Computed monthly per active seller (`seller_id × month_start`), joined to the point-in-time SCD2 `seller_tier` valid at month-end (`valid_from < next_month_start <= valid_to`):

| Component | Weight | Formula | Zero-Score Threshold |
| --- | ---: | --- | --- |
| **On-time shipping** | 30 pts | `30 * (1 - LEAST(late_shipment_rate / 0.30, 1))` | `>= 30%` late shipments |
| **Low refund rate** | 35 pts | `35 * (1 - LEAST(refund_rate / 0.35, 1))` | `>= 35%` GMV refunded |
| **Buyer review quality** | 25 pts | `25 * ((COALESCE(avg_review_rating, 4.50) - 1.0) / 4.0)` | `1.0` star average (neutral `4.50` fallback if unreviewed) |
| **Responsiveness** | 10 pts | `10 * (1 - LEAST(avg_response_hours / 24.0, 1))` | `>= 24` hours average response |

- **Bands**: `healthy` (`>= 75.00`), `watch` (`55.00 – 74.99`), `critical` (`< 55.00`).

## Category & Breakage Anomaly Metrics (`mart_category_performance`)

Compares the trailing `story_window_months` (default `3` months: Sep–Nov 2026) against the prior baseline (`21` months: Dec 2024–Aug 2026) at `category × region` grain:

- **`refund_rate_delta_pp`**: `(last_3m_refund_rate - prior_refund_rate) * 100` (percentage points).
- **`damaged_in_transit_share_last_3m`**: share of trailing 3-month refunded GMV coded `damaged_in_transit`.
- **`late_shipment_rate_last_3m`**: share of distinct trailing 3-month orders missing shipping SLA.
