with source as (
    select * from {{ ref('listings') }}
)

select
    cast(listing_id as varchar) as listing_id,
    cast(seller_id as varchar) as seller_id,
    lower(trim(cast(category as varchar))) as category,
    cast(title as varchar) as title,
    cast(unit_price_cents as bigint) as unit_price_cents,
    cast(created_at as timestamp) as created_at,
    cast(is_active as boolean) as is_active
from source
