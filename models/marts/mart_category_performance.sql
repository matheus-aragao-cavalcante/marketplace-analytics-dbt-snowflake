with items as (
    select * from {{ ref('fct_order_items') }}
),

orders_meta as (
    select
        order_id,
        is_late_shipment,
        review_rating
    from {{ ref('fct_orders') }}
),

window_bounds as (
    select
        max(order_month) as max_month,
        {{ add_months('max(order_month)', -(var('story_window_months', 3) - 1)) }} as last_3m_start
    from items
),

joined as (
    select
        i.category,
        i.seller_region as region,
        i.order_id,
        i.order_month,
        i.quantity,
        i.gmv_cents,
        i.platform_fee_cents,
        i.refund_cents,
        i.net_revenue_cents,
        i.is_damaged_in_transit_refund,
        om.is_late_shipment,
        om.review_rating,
        case when i.order_month >= wb.last_3m_start then true else false end as is_last_3m
    from items as i
    inner join orders_meta as om
        on i.order_id = om.order_id
    cross join window_bounds as wb
),

order_level_l3 as (
    select distinct
        category,
        region,
        order_id,
        is_late_shipment,
        review_rating
    from joined
    where is_last_3m
),

order_ops_l3 as (
    select
        category,
        region,
        cast(count(*) as bigint) as last_3m_orders,
        cast(sum(case when is_late_shipment then 1 else 0 end) as bigint) as last_3m_late_orders,
        cast(round(avg(cast(review_rating as decimal(10, 4))), 2) as decimal(4, 2)) as avg_review_rating_last_3m
    from order_level_l3
    group by category, region
),

agg as (
    select
        category,
        region,
        cast(count(distinct order_id) as bigint) as orders_count,
        cast(sum(quantity) as bigint) as items_sold,
        cast(sum(gmv_cents) as bigint) as gmv_cents,
        cast(sum(platform_fee_cents) as bigint) as platform_fee_cents,
        cast(sum(refund_cents) as bigint) as refund_cents,
        cast(sum(net_revenue_cents) as bigint) as net_revenue_cents,
        cast(sum(case when is_last_3m then gmv_cents else 0 end) as bigint) as last_3m_gmv_cents,
        cast(sum(case when is_last_3m then refund_cents else 0 end) as bigint) as last_3m_refund_cents,
        cast(
            sum(case when is_last_3m and is_damaged_in_transit_refund then refund_cents else 0 end)
            as bigint
        ) as last_3m_damaged_refund_cents,
        cast(sum(case when not is_last_3m then gmv_cents else 0 end) as bigint) as prior_gmv_cents,
        cast(sum(case when not is_last_3m then refund_cents else 0 end) as bigint) as prior_refund_cents
    from joined
    group by category, region
),

rates as (
    select
        a.*,
        coalesce(o.last_3m_orders, 0) as last_3m_orders,
        coalesce(o.last_3m_late_orders, 0) as last_3m_late_orders,
        o.avg_review_rating_last_3m,
        {{ safe_divide('a.platform_fee_cents', 'a.gmv_cents', 4) }} as take_rate,
        {{ safe_divide('a.refund_cents', 'a.gmv_cents', 4) }} as refund_rate,
        {{ safe_divide('a.prior_refund_cents', 'a.prior_gmv_cents', 4) }} as prior_refund_rate,
        {{ safe_divide('a.last_3m_refund_cents', 'a.last_3m_gmv_cents', 4) }} as last_3m_refund_rate,
        {{ safe_divide('a.last_3m_damaged_refund_cents', 'a.last_3m_refund_cents', 4) }} as damaged_in_transit_share_last_3m,
        {{ safe_divide('coalesce(o.last_3m_late_orders, 0)', 'coalesce(o.last_3m_orders, 0)', 4) }} as late_shipment_rate_last_3m
    from agg as a
    left join order_ops_l3 as o
        on a.category = o.category
       and a.region = o.region
)

select
    cast(category as varchar) as category,
    cast(region as varchar) as region,
    cast(orders_count as bigint) as orders_count,
    cast(items_sold as bigint) as items_sold,
    {{ cents_to_usd('gmv_cents') }} as gmv_usd,
    {{ cents_to_usd('platform_fee_cents') }} as platform_fee_usd,
    {{ cents_to_usd('refund_cents') }} as refund_usd,
    {{ cents_to_usd('net_revenue_cents') }} as net_revenue_usd,
    cast(coalesce(take_rate, 0) as decimal(10, 4)) as take_rate,
    cast(coalesce(refund_rate, 0) as decimal(10, 4)) as refund_rate,
    {{ cents_to_usd('last_3m_gmv_cents') }} as last_3m_gmv_usd,
    {{ cents_to_usd('last_3m_refund_cents') }} as last_3m_refund_usd,
    {{ cents_to_usd('prior_gmv_cents') }} as prior_gmv_usd,
    {{ cents_to_usd('prior_refund_cents') }} as prior_refund_usd,
    cast(coalesce(prior_refund_rate, 0) as decimal(10, 4)) as prior_refund_rate,
    cast(coalesce(last_3m_refund_rate, 0) as decimal(10, 4)) as last_3m_refund_rate,
    cast(
        round((coalesce(last_3m_refund_rate, 0) - coalesce(prior_refund_rate, 0)) * 100.0, 2)
        as decimal(10, 2)
    ) as refund_rate_delta_pp,
    cast(coalesce(damaged_in_transit_share_last_3m, 0) as decimal(10, 4)) as damaged_in_transit_share_last_3m,
    cast(coalesce(late_shipment_rate_last_3m, 0) as decimal(10, 4)) as late_shipment_rate_last_3m,
    cast(avg_review_rating_last_3m as decimal(4, 2)) as avg_review_rating_last_3m
from rates
