with source as (
    select * from {{ ref('seller_tier_changes') }}
)

select
    cast(tier_change_id as varchar) as tier_change_id,
    cast(seller_id as varchar) as seller_id,
    lower(trim(cast(tier as varchar))) as tier,
    cast(effective_at as timestamp) as effective_at,
    lower(trim(cast(reason as varchar))) as reason
from source
