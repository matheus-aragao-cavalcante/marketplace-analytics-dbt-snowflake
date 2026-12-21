with source as (
    select * from {{ ref('buyers') }}
)

select
    cast(buyer_id as varchar) as buyer_id,
    lower(trim(cast(region as varchar))) as region,
    lower(trim(cast(acquisition_channel as varchar))) as acquisition_channel,
    cast(created_at as timestamp) as created_at
from source
