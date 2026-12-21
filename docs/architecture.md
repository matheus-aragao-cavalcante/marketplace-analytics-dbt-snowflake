# Architecture — Kestrelloom Market Analytics

## Overview

`marketplace-analytics-dbt-snowflake` models a fictional two-sided handmade-goods marketplace (**Kestrelloom Market**) across 4 fulfillment regions (`northeast`, `midwest`, `south`, `west`) and 8 artisan categories over a 24-month window (`2024-12-01` through `2026-11-30`).

The same dbt Core 1.12 codebase runs locally and in CI on **DuckDB** (`marketplace.duckdb`) and targets **Snowflake** in production via environment-variable-only profiles (`profiles.yml`), cross-database macros (`macros/cross_db.sql`), a Snowflake Semantic View operation (`macros/create_semantic_view.sql`), and Snowflake Data Metric Functions (`macros/attach_snowflake_dmfs.sql`).

## Layer Breakdown

### 1. Synthetic Source Generation (`data_gen/generate.py` -> `seeds/*.csv`)
- Pure Python 3.12 standard library generator using `random.Random(42)` for reproducible builds.
- Writes 11 normalized source tables totaling ~100k rows: `sellers`, `seller_tier_changes`, `buyers`, `listings`, `orders`, `order_items`, `payments`, `refunds`, `shipments`, `reviews`, and `fee_schedule`.
- Enforces payment-to-order settlement consistency, strictly ordered seller tier transitions, and an embedded operational incident in the final 3 months (`2026-09` through `2026-11`): shipping breakage (`damaged_in_transit`) spikes for **Ceramics** studios in the **Midwest**, lowering buyer reviews, raising late shipments, and triggering seller health drops and `at_risk` tier downgrades.

### 2. Staging Layer (`models/staging/`, schema `*_staging`, views)
- One 1:1 staging model per source table (`stg_kestrelloom__*`, 11 views).
- Standardizes case/whitespace, explicitly casts strings to `timestamp`, `date`, `bigint`, `integer`, `boolean`, and `decimal`, handles open-ended `fee_schedule.effective_to` dates (`coalesce(..., date '2099-12-31')`), and preserves monetary figures in exact integer USD cents.

### 3. SCD Type 2 Snapshot (`snapshots/_snapshots.yml`, schema `*_snapshots`)
- `snap_seller_tiers` uses dbt's YAML snapshot format (`strategy: timestamp`, `updated_at: tier_updated_at`, `dbt_valid_to_current: "cast('9999-12-31' as timestamp)"`) over `stg_kestrelloom__sellers`.
- Captures ongoing tier changes on every production build without losing historical versions.

### 4. Intermediate Layer (`models/intermediate/`, schema `*_intermediate`, views)
- `int_order_items_enriched`: Filters out cancelled orders, joins item GMV to the effective-dated `fee_schedule` via a date-range join (`order_date between effective_from and effective_to`), aggregates item-level refunds, and computes proportional commission fee reversals (`net_revenue_cents = platform_fee_cents - refunded_fee_cents`).
- `int_seller_tier_history`: Stitches historical `stg_kestrelloom__seller_tier_changes` records strictly before each seller's earliest snapshot observation with live SCD2 rows from `snap_seller_tiers`, emitting continuous, non-overlapping `[valid_from, valid_to)` intervals.

### 5. Contracted Marts (`models/marts/`, default target schema, tables)
Every mart enforces a dbt **model contract** (`contract: {enforced: true}`) with explicit column casts matching the declared types on both DuckDB and Snowflake:

| Model | Grain | Key Logic |
| --- | --- | --- |
| `fct_order_items` | `order_item_id` | Non-cancelled line-item GMV, effective-dated fee rate, refund, net revenue |
| `fct_orders` | `order_id` | Order rollup of items, settled payments, shipment SLA, reviews, buyer repeat sequence |
| `mart_marketplace_monthly` | `month_start` | Monthly GMV, orders, AOV, effective take rate, refund rate, net revenue, active/repeat buyers |
| `mart_seller_health` | `seller_id × month_start` | Composite 0–100 seller health score + band + month-end SCD2 seller tier |
| `mart_buyer_cohorts` | `cohort_month × months_since_first_order` | Dense cohort retention matrix and cumulative GMV per acquired buyer |
| `mart_category_performance` | `category × region` | 24M commercial metrics + trailing-3M vs prior-21M refund delta and breakage share |

### 6. Semantic Layer & Snowflake Governance (`models/semantic/`, `macros/`)
- **MetricFlow Semantic Layer**: `time_spine_daily` provides the day-grain time spine; `fct_orders` registers the `marketplace_orders` semantic model with simple metrics (`gmv`, `platform_fees`, `net_revenue`, `refunded_gmv`, `orders_count`, `active_buyers`); `models/semantic/_metrics.yml` defines ratio metrics (`take_rate`, `refund_rate`, `avg_order_value`).
- **Snowflake Semantic View**: `macros/create_semantic_view.sql` renders and deploys `KESTRELLOOM_MARKETPLACE_SV` linking `FCT_ORDERS`, `FCT_ORDER_ITEMS`, and `MART_SELLER_HEALTH` with governed dimensions and metrics (rendered DDL saved in [semantic_view.sql](semantic_view.sql)).
- **Snowflake Data Metric Functions**: `macros/attach_snowflake_dmfs.sql` attaches `SNOWFLAKE.CORE.NULL_COUNT`, `DUPLICATE_COUNT`, and `FRESHNESS` on a 60-minute schedule to Snowflake raw tables, executing as a clean no-op on DuckDB.

### 7. Reporting Assets (`scripts/kpis.py` -> `scripts/render_readme_assets.py`)
- `scripts/kpis.py` queries `marketplace.duckdb` and reads `target/manifest.json` to produce `docs/kpis.json` — the single source of truth for every figure displayed in the dashboard and README.
- `scripts/render_readme_assets.py` reads `docs/kpis.json` and writes theme-aware light/dark SVG heroes and executive dashboards into `docs/assets/`.

## Entity Relationship Diagram (Marts)

```mermaid
erDiagram
    FCT_ORDERS ||--|{ FCT_ORDER_ITEMS : "contains"
    FCT_ORDERS }o--|| MART_MARKETPLACE_MONTHLY : "rolls up by order_month"
    FCT_ORDERS }o--|| MART_SELLER_HEALTH : "rolls up by seller_id, month_start"
    FCT_ORDERS }o--|| MART_BUYER_COHORTS : "groups by first_order_month"
    FCT_ORDER_ITEMS }o--|| MART_CATEGORY_PERFORMANCE : "aggregates by category, region"
    TIME_SPINE_DAILY ||--o{ FCT_ORDERS : "semantic time spine (order_date)"
```
