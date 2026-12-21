with source as (
    select * from {{ ref('sellers') }}
)

select
    cast(seller_id as varchar) as seller_id,
    cast(shop_name as varchar) as shop_name,
    lower(trim(cast(region as varchar))) as region,
    lower(trim(cast(primary_category as varchar))) as primary_category,
    lower(trim(cast(current_tier as varchar))) as current_tier,
    cast(avg_response_hours as decimal(6, 2)) as avg_response_hours,
    cast(joined_at as timestamp) as joined_at,
    cast(tier_updated_at as timestamp) as tier_updated_at
from source
