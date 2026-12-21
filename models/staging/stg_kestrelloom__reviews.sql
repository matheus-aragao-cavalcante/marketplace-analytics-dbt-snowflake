with source as (
    select * from {{ ref('reviews') }}
)

select
    cast(review_id as varchar) as review_id,
    cast(order_id as varchar) as order_id,
    cast(buyer_id as varchar) as buyer_id,
    cast(seller_id as varchar) as seller_id,
    cast(rating as integer) as rating,
    cast(reviewed_at as timestamp) as reviewed_at
from source
