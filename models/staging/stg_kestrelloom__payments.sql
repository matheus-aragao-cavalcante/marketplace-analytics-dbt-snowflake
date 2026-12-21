with source as (
    select * from {{ ref('payments') }}
)

select
    cast(payment_id as varchar) as payment_id,
    cast(order_id as varchar) as order_id,
    lower(trim(cast(payment_type as varchar))) as payment_type,
    cast(amount_cents as bigint) as amount_cents,
    lower(trim(cast(payment_status as varchar))) as payment_status,
    cast(processed_at as timestamp) as processed_at
from source
