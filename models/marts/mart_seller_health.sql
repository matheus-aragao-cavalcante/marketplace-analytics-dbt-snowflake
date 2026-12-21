with seller_monthly as (
    select
        seller_id,
        order_month as month_start,
        cast(count(*) as bigint) as orders_count,
        cast(sum(gmv_cents) as bigint) as gmv_cents,
        cast(sum(refund_cents) as bigint) as refund_cents,
        cast(sum(case when is_late_shipment then 1 else 0 end) as bigint) as late_shipments_count,
        cast(sum(case when has_damaged_in_transit_refund then 1 else 0 end) as bigint) as damaged_orders_count,
        cast(count(review_rating) as bigint) as reviewed_orders_count,
        cast(round(avg(cast(review_rating as decimal(10, 4))), 2) as decimal(4, 2)) as avg_review_rating
    from {{ ref('fct_orders') }}
    group by seller_id, order_month
),

sellers as (
    select
        seller_id,
        shop_name,
        region,
        primary_category,
        avg_response_hours
    from {{ ref('stg_kestrelloom__sellers') }}
),

tier_history as (
    select
        seller_id,
        seller_tier,
        valid_from,
        valid_to
    from {{ ref('int_seller_tier_history') }}
),

enriched as (
    select
        sm.seller_id,
        sm.month_start,
        s.shop_name,
        s.region,
        s.primary_category,
        coalesce(th.seller_tier, 'standard') as seller_tier,
        sm.orders_count,
        sm.gmv_cents,
        sm.refund_cents,
        {{ safe_divide('sm.late_shipments_count', 'sm.orders_count', 4) }} as late_shipment_rate,
        {{ safe_divide('sm.refund_cents', 'sm.gmv_cents', 4) }} as refund_rate,
        {{ safe_divide('sm.damaged_orders_count', 'sm.orders_count', 4) }} as damaged_in_transit_order_rate,
        sm.reviewed_orders_count,
        sm.avg_review_rating,
        s.avg_response_hours
    from seller_monthly as sm
    inner join sellers as s
        on sm.seller_id = s.seller_id
    left join tier_history as th
        on sm.seller_id = th.seller_id
       and th.valid_from < cast({{ add_months('sm.month_start', 1) }} as timestamp)
       and th.valid_to >= cast({{ add_months('sm.month_start', 1) }} as timestamp)
),

scored as (
    select
        *,
        cast(
            round(
                greatest(
                    cast(0.0 as decimal(18, 6)),
                    least(
                        cast(100.0 as decimal(18, 6)),
                        cast(30.0 as decimal(18, 6))
                            * (cast(1.0 as decimal(18, 6)) - least(cast(coalesce(late_shipment_rate, 0) as decimal(18, 6)) / cast(0.30 as decimal(18, 6)), cast(1.0 as decimal(18, 6))))
                        + cast(35.0 as decimal(18, 6))
                            * (cast(1.0 as decimal(18, 6)) - least(cast(coalesce(refund_rate, 0) as decimal(18, 6)) / cast(0.35 as decimal(18, 6)), cast(1.0 as decimal(18, 6))))
                        + cast(25.0 as decimal(18, 6))
                            * ((cast(coalesce(avg_review_rating, 4.50) as decimal(18, 6)) - cast(1.0 as decimal(18, 6))) / cast(4.0 as decimal(18, 6)))
                        + cast(10.0 as decimal(18, 6))
                            * (cast(1.0 as decimal(18, 6)) - least(cast(avg_response_hours as decimal(18, 6)) / cast(24.0 as decimal(18, 6)), cast(1.0 as decimal(18, 6))))
                    )
                ),
                2
            )
            as decimal(5, 2)
        ) as health_score
    from enriched
)

select
    cast(seller_id as varchar) as seller_id,
    cast(month_start as date) as month_start,
    cast(shop_name as varchar) as shop_name,
    cast(region as varchar) as region,
    cast(primary_category as varchar) as primary_category,
    cast(seller_tier as varchar) as seller_tier,
    cast(orders_count as bigint) as orders_count,
    {{ cents_to_usd('gmv_cents') }} as gmv_usd,
    {{ cents_to_usd('refund_cents') }} as refund_usd,
    cast(coalesce(late_shipment_rate, 0) as decimal(10, 4)) as late_shipment_rate,
    cast(coalesce(refund_rate, 0) as decimal(10, 4)) as refund_rate,
    cast(coalesce(damaged_in_transit_order_rate, 0) as decimal(10, 4)) as damaged_in_transit_order_rate,
    cast(reviewed_orders_count as bigint) as reviewed_orders_count,
    cast(avg_review_rating as decimal(4, 2)) as avg_review_rating,
    cast(avg_response_hours as decimal(6, 2)) as avg_response_hours,
    cast(health_score as decimal(5, 2)) as health_score,
    cast(
        case
            when health_score >= 75.00 then 'healthy'
            when health_score >= 55.00 then 'watch'
            else 'critical'
        end
        as varchar
    ) as health_band
from scored
