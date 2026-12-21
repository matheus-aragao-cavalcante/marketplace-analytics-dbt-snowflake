-- Invariant: Order-item totals must reconcile exactly (to the cent) to order totals.
with items as (
    select
        order_id,
        sum(gmv_cents) as item_gmv_cents,
        sum(platform_fee_cents) as item_fee_cents,
        sum(refund_cents) as item_refund_cents,
        sum(net_revenue_cents) as item_net_rev_cents
    from {{ ref('fct_order_items') }}
    group by order_id
),

orders as (
    select
        order_id,
        gmv_cents,
        platform_fee_cents,
        refund_cents,
        net_revenue_cents
    from {{ ref('fct_orders') }}
)

select
    coalesce(i.order_id, o.order_id) as order_id
from items as i
full outer join orders as o
    on i.order_id = o.order_id
where i.order_id is null
   or o.order_id is null
   or i.item_gmv_cents <> o.gmv_cents
   or i.item_fee_cents <> o.platform_fee_cents
   or i.item_refund_cents <> o.refund_cents
   or i.item_net_rev_cents <> o.net_revenue_cents
