{% macro create_semantic_view(dry_run=false) %}
{#
    Renders and (on Snowflake targets) executes a Snowflake Semantic View over the
    Kestrelloom Market gold marts. On non-Snowflake targets or when dry_run=true,
    logs the rendered DDL so it can be reviewed or captured to docs/semantic_view.sql.

    Usage:
      dbt run-operation create_semantic_view --profiles-dir . --target duckdb
      dbt run-operation create_semantic_view --profiles-dir . --target snowflake
#}
{% set db = target.database if target.type == 'snowflake' and target.database else 'KESTRELLOOM' %}
{% set schema = target.schema if target.type == 'snowflake' and target.schema else 'MARKETPLACE' %}

{% set ddl %}
CREATE OR REPLACE SEMANTIC VIEW {{ db }}.{{ schema }}.KESTRELLOOM_MARKETPLACE_SV
  TABLES (
    orders AS {{ db }}.{{ schema }}.FCT_ORDERS
      PRIMARY KEY (order_id)
      COMMENT = 'Non-cancelled Kestrelloom marketplace orders at order grain',
    order_items AS {{ db }}.{{ schema }}.FCT_ORDER_ITEMS
      PRIMARY KEY (order_item_id)
      COMMENT = 'Order line items with effective-dated take rates and item-level refunds',
    seller_health AS {{ db }}.{{ schema }}.MART_SELLER_HEALTH
      PRIMARY KEY (seller_id, month_start)
      COMMENT = 'Monthly seller operational scorecard and SCD2 point-in-time tier'
  )
  RELATIONSHIPS (
    order_items_to_orders AS
      order_items (order_id) REFERENCES orders (order_id),
    orders_to_seller_health AS
      orders (seller_id, order_month) REFERENCES seller_health (seller_id, month_start)
  )
  FACTS (
    orders.gmv_usd AS gmv_usd
      COMMENT = 'Gross merchandise value in USD excluding shipping',
    orders.platform_fee_usd AS platform_fee_usd
      COMMENT = 'Marketplace commission fee at the order-date category take rate',
    orders.net_revenue_usd AS net_revenue_usd
      COMMENT = 'Platform fees net of proportional fee reversals on refunded items',
    orders.refund_usd AS refund_usd
      COMMENT = 'Merchandise value refunded to buyers in USD',
    order_items.item_gmv_usd AS gmv_usd
      COMMENT = 'Line-item gross merchandise value in USD',
    order_items.item_refund_usd AS refund_usd
      COMMENT = 'Line-item refunded merchandise value in USD'
  )
  DIMENSIONS (
    orders.order_date AS order_date
      COMMENT = 'UTC calendar date of order placement',
    orders.order_month AS order_month
      COMMENT = 'First day of order placement month',
    orders.seller_region AS seller_region
      COMMENT = 'Geographic region of the fulfilling artisan studio',
    orders.primary_category AS primary_category
      COMMENT = 'Primary handmade goods category of the order',
    orders.order_status AS order_status
      COMMENT = 'Order fulfillment and refund status',
    orders.is_repeat_order AS is_repeat_order
      COMMENT = 'True when the buyer placed a prior non-cancelled order',
    order_items.category AS category
      COMMENT = 'Handmade product category of the line item',
    seller_health.seller_tier AS seller_tier
      COMMENT = 'SCD2 seller tier valid at month-end (new, standard, star, at_risk)',
    seller_health.health_band AS health_band
      COMMENT = 'Seller operational health band (healthy, watch, critical)'
  )
  METRICS (
    orders.gmv AS SUM(orders.gmv_usd)
      COMMENT = 'Total Gross Merchandise Value in USD',
    orders.platform_fees AS SUM(orders.platform_fee_usd)
      COMMENT = 'Total commission fees collected in USD',
    orders.net_revenue AS SUM(orders.net_revenue_usd)
      COMMENT = 'Total net marketplace revenue in USD',
    orders.refunded_gmv AS SUM(orders.refund_usd)
      COMMENT = 'Total refunded merchandise value in USD',
    orders.orders_count AS COUNT(orders.order_id)
      COMMENT = 'Total non-cancelled marketplace orders',
    orders.active_buyers AS COUNT(DISTINCT orders.buyer_id)
      COMMENT = 'Distinct buyers placing at least one valid order',
    orders.take_rate AS SUM(orders.platform_fee_usd) / NULLIF(SUM(orders.gmv_usd), 0)
      COMMENT = 'Effective marketplace commission take rate (platform fees / GMV)',
    orders.refund_rate AS SUM(orders.refund_usd) / NULLIF(SUM(orders.gmv_usd), 0)
      COMMENT = 'Share of gross merchandise value refunded to buyers',
    orders.avg_order_value AS SUM(orders.gmv_usd) / NULLIF(COUNT(orders.order_id), 0)
      COMMENT = 'Average gross merchandise value per valid order'
  )
  COMMENT = 'Kestrelloom Market governed semantic view for BI tools and SQL consumers';
{% endset %}

{{ log("=== Rendered Snowflake Semantic View DDL ===", info=True) }}
{{ log(ddl, info=True) }}

{% if target.type == 'snowflake' and not dry_run %}
    {{ log("Executing CREATE OR REPLACE SEMANTIC VIEW on Snowflake...", info=True) }}
    {% do run_query(ddl) %}
    {{ log("Created semantic view " ~ db ~ "." ~ schema ~ ".KESTRELLOOM_MARKETPLACE_SV", info=True) }}
{% else %}
    {{ log("Dry-run / non-Snowflake target (" ~ target.type ~ "): DDL logged only, not executed.", info=True) }}
{% endif %}
{% endmacro %}
