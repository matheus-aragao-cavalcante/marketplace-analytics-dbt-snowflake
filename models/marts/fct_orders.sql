with orders as (
    select *
    from {{ ref('stg_kestrelloom__orders') }}
    where order_status <> 'cancelled'
),

items_agg as (
    select
        order_id,
        cast(count(*) as integer) as item_count,
        cast(sum(quantity) as integer) as units_sold,
        min(category) as primary_category,
        cast(sum(gmv_cents) as bigint) as gmv_cents,
        cast(sum(platform_fee_cents) as bigint) as platform_fee_cents,
        cast(sum(refund_cents) as bigint) as refund_cents,
        cast(sum(net_revenue_cents) as bigint) as net_revenue_cents,
        max(case when is_damaged_in_transit_refund then 1 else 0 end) as damaged_in_transit_flag
    from {{ ref('fct_order_items') }}
    group by order_id
),

sellers as (
    select
        seller_id,
        region as seller_region
    from {{ ref('stg_kestrelloom__sellers') }}
),

payments_agg as (
    select
        order_id,
        cast(
            sum(case when payment_type = 'captured' and payment_status = 'settled' then amount_cents else 0 end)
            as bigint
        ) as captured_payment_cents,
        cast(
            sum(case when payment_type = 'refunded' and payment_status = 'settled' then amount_cents else 0 end)
            as bigint
        ) as refunded_payment_cents
    from {{ ref('stg_kestrelloom__payments') }}
    group by order_id
),

shipments as (
    select
        order_id,
        carrier,
        shipped_at,
        delivered_at,
        is_late
    from {{ ref('stg_kestrelloom__shipments') }}
),

reviews as (
    select
        order_id,
        rating as review_rating
    from {{ ref('stg_kestrelloom__reviews') }}
),

sequenced as (
    select
        o.order_id,
        o.buyer_id,
        o.seller_id,
        o.order_created_at,
        o.order_date,
        o.order_month,
        o.order_status,
        s.seller_region,
        ia.primary_category,
        ia.item_count,
        ia.units_sold,
        o.shipping_cents,
        ia.gmv_cents,
        ia.platform_fee_cents,
        ia.refund_cents,
        ia.net_revenue_cents,
        coalesce(p.captured_payment_cents, 0) as captured_payment_cents,
        coalesce(p.refunded_payment_cents, 0) as refunded_payment_cents,
        sh.carrier,
        sh.shipped_at,
        sh.delivered_at,
        coalesce(sh.is_late, false) as is_late_shipment,
        rev.review_rating,
        case when ia.damaged_in_transit_flag = 1 then true else false end as has_damaged_in_transit_refund,
        row_number() over (partition by o.buyer_id order by o.order_created_at, o.order_id) as buyer_order_number,
        min(o.order_month) over (partition by o.buyer_id) as first_order_month
    from orders as o
    inner join items_agg as ia
        on o.order_id = ia.order_id
    inner join sellers as s
        on o.seller_id = s.seller_id
    left join payments_agg as p
        on o.order_id = p.order_id
    left join shipments as sh
        on o.order_id = sh.order_id
    left join reviews as rev
        on o.order_id = rev.order_id
)

select
    cast(order_id as varchar) as order_id,
    cast(buyer_id as varchar) as buyer_id,
    cast(seller_id as varchar) as seller_id,
    cast(order_created_at as timestamp) as order_created_at,
    cast(order_date as date) as order_date,
    cast(order_month as date) as order_month,
    cast(order_status as varchar) as order_status,
    cast(seller_region as varchar) as seller_region,
    cast(primary_category as varchar) as primary_category,
    cast(item_count as integer) as item_count,
    cast(units_sold as integer) as units_sold,
    cast(shipping_cents as bigint) as shipping_cents,
    cast(gmv_cents as bigint) as gmv_cents,
    cast(platform_fee_cents as bigint) as platform_fee_cents,
    cast(refund_cents as bigint) as refund_cents,
    cast(net_revenue_cents as bigint) as net_revenue_cents,
    cast(captured_payment_cents as bigint) as captured_payment_cents,
    cast(refunded_payment_cents as bigint) as refunded_payment_cents,
    {{ cents_to_usd('gmv_cents') }} as gmv_usd,
    {{ cents_to_usd('platform_fee_cents') }} as platform_fee_usd,
    {{ cents_to_usd('refund_cents') }} as refund_usd,
    {{ cents_to_usd('net_revenue_cents') }} as net_revenue_usd,
    {{ safe_divide('platform_fee_cents', 'gmv_cents', 4) }} as effective_take_rate,
    cast(carrier as varchar) as carrier,
    cast(shipped_at as timestamp) as shipped_at,
    cast(delivered_at as timestamp) as delivered_at,
    cast(is_late_shipment as boolean) as is_late_shipment,
    cast(review_rating as integer) as review_rating,
    cast(has_damaged_in_transit_refund as boolean) as has_damaged_in_transit_refund,
    cast(buyer_order_number as integer) as buyer_order_number,
    cast(first_order_month as date) as first_order_month,
    cast(case when buyer_order_number > 1 then true else false end as boolean) as is_repeat_order
from sequenced
