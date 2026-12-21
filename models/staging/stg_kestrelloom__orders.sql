with source as (
    select * from {{ ref('orders') }}
),

typed as (
    select
        cast(order_id as varchar) as order_id,
        cast(buyer_id as varchar) as buyer_id,
        cast(seller_id as varchar) as seller_id,
        cast(order_created_at as timestamp) as order_created_at,
        lower(trim(cast(status as varchar))) as order_status,
        cast(shipping_cents as bigint) as shipping_cents,
        upper(trim(cast(currency as varchar))) as currency
    from source
)

select
    order_id,
    buyer_id,
    seller_id,
    order_created_at,
    cast(order_created_at as date) as order_date,
    cast(date_trunc('month', cast(order_created_at as date)) as date) as order_month,
    order_status,
    shipping_cents,
    currency
from typed
