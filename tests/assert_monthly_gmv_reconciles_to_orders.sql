-- Invariant: Monthly mart totals must reconcile exactly to fct_orders by month.
with monthly_from_orders as (
    select
        order_month as month_start,
        count(*) as orders_count,
        sum(gmv_usd) as gmv_usd,
        sum(platform_fee_usd) as platform_fee_usd,
        sum(refund_usd) as refund_usd,
        sum(net_revenue_usd) as net_revenue_usd
    from {{ ref('fct_orders') }}
    group by order_month
),

mart as (
    select
        month_start,
        orders_count,
        gmv_usd,
        platform_fee_usd,
        refund_usd,
        net_revenue_usd
    from {{ ref('mart_marketplace_monthly') }}
)

select
    coalesce(o.month_start, m.month_start) as month_start
from monthly_from_orders as o
full outer join mart as m
    on o.month_start = m.month_start
where o.month_start is null
   or m.month_start is null
   or o.orders_count <> m.orders_count
   or o.gmv_usd <> m.gmv_usd
   or o.platform_fee_usd <> m.platform_fee_usd
   or o.refund_usd <> m.refund_usd
   or o.net_revenue_usd <> m.net_revenue_usd
