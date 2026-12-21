-- Invariant: Category x region GMV and platform fees must sum exactly to fct_order_items.
with from_items as (
    select
        sum(gmv_usd) as total_gmv_usd,
        sum(platform_fee_usd) as total_fee_usd,
        sum(refund_usd) as total_refund_usd,
        sum(net_revenue_usd) as total_net_rev_usd
    from {{ ref('fct_order_items') }}
),

from_mart as (
    select
        sum(gmv_usd) as total_gmv_usd,
        sum(platform_fee_usd) as total_fee_usd,
        sum(refund_usd) as total_refund_usd,
        sum(net_revenue_usd) as total_net_rev_usd
    from {{ ref('mart_category_performance') }}
)

select
    i.total_gmv_usd as item_gmv,
    m.total_gmv_usd as mart_gmv
from from_items as i
cross join from_mart as m
where i.total_gmv_usd <> m.total_gmv_usd
   or i.total_fee_usd <> m.total_fee_usd
   or i.total_refund_usd <> m.total_refund_usd
   or i.total_net_rev_usd <> m.total_net_rev_usd
