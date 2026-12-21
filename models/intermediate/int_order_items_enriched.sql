with order_items as (
    select * from {{ ref('stg_kestrelloom__order_items') }}
),

orders as (
    select *
    from {{ ref('stg_kestrelloom__orders') }}
    where order_status <> 'cancelled'
),

sellers as (
    select
        seller_id,
        region as seller_region,
        primary_category as seller_primary_category
    from {{ ref('stg_kestrelloom__sellers') }}
),

buyers as (
    select
        buyer_id,
        region as buyer_region,
        acquisition_channel
    from {{ ref('stg_kestrelloom__buyers') }}
),

fee_schedule as (
    select * from {{ ref('stg_kestrelloom__fee_schedule') }}
),

item_refunds as (
    select
        order_item_id,
        cast(sum(refund_amount_cents) as bigint) as refund_cents,
        max(case when reason_code = 'damaged_in_transit' then 1 else 0 end) as damaged_in_transit_flag,
        min(reason_code) as primary_refund_reason
    from {{ ref('stg_kestrelloom__refunds') }}
    group by order_item_id
),

joined as (
    select
        oi.order_item_id,
        oi.order_id,
        o.buyer_id,
        o.seller_id,
        oi.listing_id,
        o.order_created_at,
        o.order_date,
        o.order_month,
        o.order_status,
        oi.category,
        s.seller_region,
        b.buyer_region,
        b.acquisition_channel,
        oi.quantity,
        oi.unit_price_cents,
        oi.item_gmv_cents as gmv_cents,
        f.fee_schedule_id,
        f.take_rate as applied_take_rate,
        cast(round(cast(oi.item_gmv_cents as decimal(18, 4)) * f.take_rate, 0) as bigint) as platform_fee_cents,
        cast(coalesce(r.refund_cents, 0) as bigint) as refund_cents,
        cast(
            round(cast(coalesce(r.refund_cents, 0) as decimal(18, 4)) * f.take_rate, 0)
            as bigint
        ) as refunded_fee_cents,
        case when coalesce(r.damaged_in_transit_flag, 0) = 1 then true else false end as is_damaged_in_transit_refund,
        r.primary_refund_reason
    from order_items as oi
    inner join orders as o
        on oi.order_id = o.order_id
    inner join sellers as s
        on o.seller_id = s.seller_id
    inner join buyers as b
        on o.buyer_id = b.buyer_id
    inner join fee_schedule as f
        on oi.category = f.category
       and o.order_date >= f.effective_from
       and o.order_date <= f.effective_to
    left join item_refunds as r
        on oi.order_item_id = r.order_item_id
)

select
    order_item_id,
    order_id,
    buyer_id,
    seller_id,
    listing_id,
    order_created_at,
    order_date,
    order_month,
    order_status,
    category,
    seller_region,
    buyer_region,
    acquisition_channel,
    quantity,
    unit_price_cents,
    gmv_cents,
    fee_schedule_id,
    applied_take_rate,
    platform_fee_cents,
    refund_cents,
    refunded_fee_cents,
    cast(platform_fee_cents - refunded_fee_cents as bigint) as net_revenue_cents,
    {{ cents_to_usd('gmv_cents') }} as gmv_usd,
    {{ cents_to_usd('platform_fee_cents') }} as platform_fee_usd,
    {{ cents_to_usd('refund_cents') }} as refund_usd,
    {{ cents_to_usd('platform_fee_cents - refunded_fee_cents') }} as net_revenue_usd,
    is_damaged_in_transit_refund,
    primary_refund_reason
from joined
