with source as (
    select * from {{ ref('order_items') }}
)

select
    cast(order_item_id as varchar) as order_item_id,
    cast(order_id as varchar) as order_id,
    cast(listing_id as varchar) as listing_id,
    lower(trim(cast(category as varchar))) as category,
    cast(quantity as integer) as quantity,
    cast(unit_price_cents as bigint) as unit_price_cents,
    cast(cast(quantity as bigint) * cast(unit_price_cents as bigint) as bigint) as item_gmv_cents
from source
