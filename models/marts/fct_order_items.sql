with enriched as (
    select * from {{ ref('int_order_items_enriched') }}
)

select
    cast(order_item_id as varchar) as order_item_id,
    cast(order_id as varchar) as order_id,
    cast(buyer_id as varchar) as buyer_id,
    cast(seller_id as varchar) as seller_id,
    cast(listing_id as varchar) as listing_id,
    cast(order_created_at as timestamp) as order_created_at,
    cast(order_date as date) as order_date,
    cast(order_month as date) as order_month,
    cast(order_status as varchar) as order_status,
    cast(category as varchar) as category,
    cast(seller_region as varchar) as seller_region,
    cast(buyer_region as varchar) as buyer_region,
    cast(quantity as integer) as quantity,
    cast(unit_price_cents as bigint) as unit_price_cents,
    cast(gmv_cents as bigint) as gmv_cents,
    cast(fee_schedule_id as varchar) as fee_schedule_id,
    cast(applied_take_rate as decimal(6, 4)) as applied_take_rate,
    cast(platform_fee_cents as bigint) as platform_fee_cents,
    cast(refund_cents as bigint) as refund_cents,
    cast(net_revenue_cents as bigint) as net_revenue_cents,
    cast(gmv_usd as decimal(18, 2)) as gmv_usd,
    cast(platform_fee_usd as decimal(18, 2)) as platform_fee_usd,
    cast(refund_usd as decimal(18, 2)) as refund_usd,
    cast(net_revenue_usd as decimal(18, 2)) as net_revenue_usd,
    cast(is_damaged_in_transit_refund as boolean) as is_damaged_in_transit_refund,
    cast(primary_refund_reason as varchar) as primary_refund_reason
from enriched
