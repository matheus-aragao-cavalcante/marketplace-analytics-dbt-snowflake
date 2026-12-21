<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-light.svg">
    <img alt="Kestrelloom Market — Two-Sided Marketplace Analytics with dbt and Snowflake" src="docs/assets/hero-dark.svg" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/matheus-aragao-cavalcante/marketplace-analytics-dbt-snowflake/actions/workflows/ci.yml"><img src="https://github.com/matheus-aragao-cavalcante/marketplace-analytics-dbt-snowflake/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-C2553D.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.12-132238?logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/dbt%20Core-1.12-C2553D?logo=dbt&logoColor=white" alt="dbt Core 1.12">
  <img src="https://img.shields.io/badge/Snowflake-Semantic%20View%20%26%20DMFs-29B5E8?logo=snowflake&logoColor=white" alt="Snowflake">
  <img src="https://img.shields.io/badge/DuckDB-Local%20%26%20CI-132238?logo=duckdb&logoColor=FFF000" alt="DuckDB">
</p>

<p align="center">
  <img src="media/post.gif" alt="Kestrelloom Market animated walkthrough" width="720">
</p>
<p align="center">
  <sub><a href="media/post.mp4">Watch full 1080p MP4</a> · Fictional company (<b>Kestrelloom Market</b>) and 100% deterministic synthetic data (<code>--seed 42</code>).</sub>
</p>

---

**Kestrelloom Market** is a fictional two-sided marketplace for handmade artisan goods across 4 fulfillment regions and 8 craft categories over 24 months (`2024-12-01` to `2026-11-30`). This repository implements an end-to-end analytics engineering stack in **dbt Core 1.12** that builds locally and in CI on **DuckDB** (`marketplace.duckdb`) and deploys to **Snowflake** with a governed **Snowflake Semantic View**, **Data Metric Functions (DMFs)**, **YAML SCD2 snapshots**, **enforced mart contracts**, and **MetricFlow metrics**.

## Dashboard

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dashboard-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/dashboard-light.svg">
    <img alt="Kestrelloom Market Executive KPI Dashboard" src="docs/assets/dashboard-dark.svg" width="100%">
  </picture>
</p>

<p align="center"><sub>Generated directly from <code>docs/kpis.json</code> via <code>scripts/render_readme_assets.py</code> after <code>dbt build</code>. Run <code>make all</code> to reproduce every number and regenerate both light and dark SVGs.</sub></p>

## Questions this answers

Every metric below is calculated by a contracted mart and exported to `docs/kpis.json` by `scripts/kpis.py`.

| Business question | Primary mart | Governed metric(s) | What the synthetic build shows (from `docs/kpis.json`) |
| --- | --- | --- | --- |
| How are GMV, orders, AOV, effective take rate, and net revenue trending month over month? | `mart_marketplace_monthly` | `gmv`, `orders_count`, `avg_order_value`, `take_rate`, `net_revenue` | $2.97M GMV over 16,780 orders (AOV $176.94); effective take rate 12.16% and $347.9K net revenue after fee reversals on refunds (`headline`). |
| Are buyers returning after their first purchase, and how does cumulative spend per buyer grow? | `mart_buyer_cohorts`, `mart_marketplace_monthly` | `retention_rate`, `cumulative_gmv_per_buyer_usd`, `repeat_buyer_rate` | 36.8% of buyers order again in month 1; cumulative GMV per buyer grows from $287.66 (M0) to $493.15 (M12) (`cohorts`). |
| What fee rate applied on each historical order date, and how do refunds affect net revenue? | `fct_order_items`, `fct_orders` | `applied_take_rate`, `platform_fees`, `net_revenue` | Every item gets the `fee_schedule` rate valid on its `order_date`; a singular test guarantees the schedule never overlaps, so the join cannot fan out GMV. |
| Which category and region drove the recent refund spike, and why? | `mart_category_performance` | `refund_rate`, `last_3m_refund_rate`, `refund_rate_delta_pp`, `damaged_in_transit_share_last_3m` | **Ceramics × Midwest** refund rate jumps from 5.7% to 36.6% in Sep–Nov 2026 (+31.0 pp); 81% of refunded dollars are coded `damaged_in_transit` (`story`). |
| Which artisan studios lost operational health and slipped into `at_risk` tier? | `mart_seller_health` | `health_score`, `health_band`, `seller_tier` (SCD2) | Average health of Midwest ceramics studios falls from 78.9 to 36.0; 6 of 8 studios are downgraded to `at_risk`. Decision: audit parcel consolidation packaging before applying automated tier penalties. |

## Lineage

```mermaid
flowchart LR
    GEN["data_gen/generate.py\n(--seed 42, ~100k rows)"] --> SEEDS["11 Raw CSV Seeds\n(raw schema)"]
    SEEDS --> STG["11 Staging Views\n(stg_kestrelloom__*)"]
    STG --> SNAP["YAML SCD2 Snapshot\n(snap_seller_tiers)"]
    STG --> INT1["int_order_items_enriched\n(fee range join + refunds)"]
    STG --> INT2["int_seller_tier_history\n(backfill + SCD2 stitch)"]
    SNAP --> INT2
    INT1 --> FCTI["fct_order_items\n(contract)"]
    FCTI --> FCTO["fct_orders\n(contract + MetricFlow)"]
    STG --> FCTO
    FCTO --> M1["mart_marketplace_monthly\n(contract)"]
    FCTO --> M2["mart_seller_health\n(contract)"]
    INT2 --> M2
    FCTO --> M3["mart_buyer_cohorts\n(contract)"]
    FCTI --> M4["mart_category_performance\n(contract)"]
    FCTO --> M4
    SPINE["time_spine_daily"] --> MF["MetricFlow Semantic Layer\n(9 governed metrics)"]
    FCTO --> MF
    FCTO --> SFSV["Snowflake Semantic View\n(KESTRELLOOM_MARKETPLACE_SV)"]
    M2 --> SFSV
    M1 --> KPIS["scripts/kpis.py -> docs/kpis.json\n-> light/dark SVG dashboard"]
    M4 --> KPIS
```

## Run it in 2 minutes

**Prerequisites:** Python 3.12. No Snowflake account is required to run the full pipeline locally on DuckDB.

### Linux / macOS (Bash)

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python data_gen/generate.py --seed 42 --output-dir seeds
dbt build --profiles-dir . --target duckdb
python scripts/kpis.py --warehouse marketplace.duckdb --manifest target/manifest.json --output docs/kpis.json
python scripts/render_readme_assets.py --kpis docs/kpis.json --output-dir docs/assets
```

Or run the entire sequence with `make setup && make all`.

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python data_gen/generate.py --seed 42 --output-dir seeds
dbt build --profiles-dir . --target duckdb
python scripts/kpis.py --warehouse marketplace.duckdb --manifest target/manifest.json --output docs/kpis.json
python scripts/render_readme_assets.py --kpis docs/kpis.json --output-dir docs/assets
```

## Run on Snowflake

`profiles.yml` reads Snowflake settings exclusively from environment variables (see [`.env.example`](.env.example)) and provides two Snowflake targets: `snowflake` (password auth via `SNOWFLAKE_PASSWORD`) and `snowflake_keypair` (key-pair auth via `SNOWFLAKE_PRIVATE_KEY_PATH`, recommended for production).

```bash
export SNOWFLAKE_ACCOUNT="xy12345.us-east-1"
export SNOWFLAKE_USER="analytics_svc"
export SNOWFLAKE_PRIVATE_KEY_PATH="/path/to/rsa_key.p8"   # use with --target snowflake_keypair
# export SNOWFLAKE_PASSWORD="..."                         # or use with --target snowflake
export SNOWFLAKE_ROLE="ANALYTICS_ROLE"
export SNOWFLAKE_WAREHOUSE="ANALYTICS_WH"
export SNOWFLAKE_DATABASE="KESTRELLOOM"
export SNOWFLAKE_SCHEMA="MARKETPLACE"

python data_gen/generate.py --seed 42 --output-dir seeds
dbt build --profiles-dir . --target snowflake_keypair

# Deploy the governed Snowflake Semantic View (DDL documented in docs/semantic_view.sql)
dbt run-operation create_semantic_view --profiles-dir . --target snowflake_keypair

# Attach NULL_COUNT, DUPLICATE_COUNT, and FRESHNESS Data Metric Functions to raw tables
dbt run-operation attach_snowflake_dmfs --profiles-dir . --target snowflake_keypair
```

You can inspect the rendered Semantic View DDL locally without Snowflake credentials:

```bash
dbt run-operation create_semantic_view --profiles-dir . --target duckdb
```

## Quality gates

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs on every push and pull request with deprecations treated as errors (`--warn-error-options '{"error": ["Deprecations"]}'`):

| Quality gate | Count | Scope |
| --- | ---: | --- |
| dbt models | **20** | 11 staging views, 2 intermediate views, 6 mart tables, 1 semantic time spine |
| Synthetic raw seeds | **11** | ~100k deterministic rows generated at build time (`--seed 42`) |
| YAML SCD2 snapshots | **1** | `snap_seller_tiers` (timestamp strategy on `tier_updated_at`) |
| Enforced model contracts | **6** | Every mart (`fct_order_items`, `fct_orders`, and all 4 `mart_*` tables) |
| Schema & generic data tests | **236** | Uniqueness, not-null, relationships, accepted values, bounds, non-negative, composite PKs |
| Singular invariant tests | **6** | Exact penny reconciliation across items ↔ orders ↔ monthly ↔ category ↔ payments; zero overlaps in `fee_schedule` and SCD2 tier windows |
| dbt unit tests | **5** | Fee range-join boundaries, cancelled-order filtering & repeat flags, SCD2 history stitching, seller health scoring, buyer cohort cumulative GMV |
| Governed metrics | **9** | 6 simple metrics on `fct_orders` + 3 ratio metrics in `models/semantic/_metrics.yml` (mirrored in `KESTRELLOOM_MARKETPLACE_SV`) |
| Cross-platform parse | **2 targets** | `dbt parse` verified deprecation-free on both `duckdb` and `snowflake` |

## Design decisions

- **Exact integer cents through staging and facts:** Raw prices, shipping, payments, and refunds stay in `bigint` cents; commission fees and proportional refund reversals round to exact integer cents before deriving `decimal(18,2)` USD columns, eliminating penny drift across reconciliation tests.
- **Effective-dated fee range join with overlap guard:** `int_order_items_enriched` matches each item to `stg_kestrelloom__fee_schedule` on `order_date between effective_from and effective_to`, guarded by the singular test `assert_fee_schedule_no_overlaps` so a bad schedule edit can never fan out GMV.
- **Unified historical + live SCD2 seller tiers:** `snap_seller_tiers` captures ongoing tier transitions in production, while `int_seller_tier_history` stitches historical `seller_tier_changes` prior to the first snapshot timestamp so all 24 historical months and future runs share one continuous non-overlapping SCD2 timeline.
- **Dual-dialect portability with zero external package drift:** Cross-database date math (`add_days`, `add_months`, `months_between`) and custom generic tests live directly in `macros/` and `tests/generic/`, ensuring deterministic SQL across DuckDB and Snowflake with zero third-party deprecation warnings.
- **Snowflake-native governance without breaking local builds:** Both `create_semantic_view` and `attach_snowflake_dmfs` issue Snowflake DDL on a Snowflake target and only log (or no-op) on DuckDB, so local and CI builds never depend on a Snowflake account.

## Limitations

- **Synthetic dataset:** All studios, buyers, orders, and the Midwest ceramics shipping-breakage incident are synthetic (`data_gen/generate.py`) and intended for portfolio demonstration.
- **Snowflake execution validated via offline parse:** CI executes the full data build, tests, and asset pipeline on DuckDB and validates Snowflake compilation/parsing via `dbt parse --target snowflake` with dummy environment variables; live execution of `CREATE OR REPLACE SEMANTIC VIEW` and `ADD DATA METRIC FUNCTION` requires a Snowflake account with Enterprise Edition (for DMFs) and Semantic Views enabled.
- **Order-cohort refund attribution:** Refunds are attributed to the parent order's placement month (`order_month`) for cohort-accurate refund rates rather than cash-accounting refund settlement month.

## Deep dives

<details>
<summary><b>Data model ERD (Marts &amp; Semantic Spine)</b></summary>

```mermaid
erDiagram
    FCT_ORDERS ||--|{ FCT_ORDER_ITEMS : "contains"
    FCT_ORDERS }o--|| MART_MARKETPLACE_MONTHLY : "rolls up monthly"
    FCT_ORDERS }o--|| MART_SELLER_HEALTH : "scores seller x month"
    FCT_ORDERS }o--|| MART_BUYER_COHORTS : "tracks buyer cohorts"
    FCT_ORDER_ITEMS }o--|| MART_CATEGORY_PERFORMANCE : "aggregates category x region"
    TIME_SPINE_DAILY ||--o{ FCT_ORDERS : "MetricFlow day spine"
```

See [docs/architecture.md](docs/architecture.md) for the complete layer breakdown.

</details>

<details>
<summary><b>Metric definitions &amp; Seller Health formula</b></summary>

- **GMV**: `SUM(quantity * unit_price_cents) / 100` for non-cancelled orders (excludes shipping).
- **Platform Fees**: `SUM(ROUND(item_gmv_cents * applied_take_rate, 0)) / 100` using the take rate effective on `order_date`.
- **Net Revenue**: `Platform Fees - SUM(ROUND(refund_cents * applied_take_rate, 0)) / 100`.
- **Take Rate**: `Platform Fees / GMV`.
- **Refund Rate**: `Refunded GMV / GMV`.
- **Seller Health Score (0–100)**: 30% on-time shipping (0 at >=30% late) + 35% low refund rate (0 at >=35% refunded) + 25% buyer star rating (1–5 scale, 4.5 neutral fallback) + 10% response speed (0 at >=24h). Bands: `healthy` (>=75), `watch` (55–74.99), `critical` (<55).

See [docs/metrics.md](docs/metrics.md) for every formula, grain, and edge case, and [docs/semantic_view.sql](docs/semantic_view.sql) for the full Snowflake Semantic View DDL.

</details>

## License

MIT License — see [LICENSE](LICENSE).
