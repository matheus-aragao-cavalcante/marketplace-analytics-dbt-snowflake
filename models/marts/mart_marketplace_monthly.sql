with monthly as (
    select
        order_month as month_start,
        cast(count(*) as bigint) as orders_count,
        cast(sum(gmv_cents) as bigint) as gmv_cents,
        cast(sum(platform_fee_cents) as bigint) as platform_fee_cents,
        cast(sum(refund_cents) as bigint) as refund_cents,
        cast(sum(net_revenue_cents) as bigint) as net_revenue_cents,
        cast(count(distinct buyer_id) as bigint) as active_buyers,
        cast(count(distinct seller_id) as bigint) as active_sellers,
        cast(count(distinct case when is_repeat_order then buyer_id end) as bigint) as repeat_buyers
    from {{ ref('fct_orders') }}
    group by order_month
)

select
    cast(month_start as date) as month_start,
    cast(orders_count as bigint) as orders_count,
    {{ cents_to_usd('gmv_cents') }} as gmv_usd,
    cast(
        round(
            cast(gmv_cents as decimal(18, 4)) / (100.0 * cast(orders_count as decimal(18, 4))),
            2
        )
        as decimal(18, 2)
    ) as aov_usd,
    {{ cents_to_usd('platform_fee_cents') }} as platform_fee_usd,
    {{ safe_divide('platform_fee_cents', 'gmv_cents', 4) }} as take_rate,
    {{ cents_to_usd('refund_cents') }} as refund_usd,
    {{ safe_divide('refund_cents', 'gmv_cents', 4) }} as refund_rate,
    {{ cents_to_usd('net_revenue_cents') }} as net_revenue_usd,
    cast(active_buyers as bigint) as active_buyers,
    cast(active_sellers as bigint) as active_sellers,
    cast(repeat_buyers as bigint) as repeat_buyers,
    {{ safe_divide('repeat_buyers', 'active_buyers', 4) }} as repeat_buyer_rate
from monthly
