with source as (
    select * from {{ ref('refunds') }}
)

select
    cast(refund_id as varchar) as refund_id,
    cast(order_id as varchar) as order_id,
    cast(order_item_id as varchar) as order_item_id,
    cast(refund_amount_cents as bigint) as refund_amount_cents,
    lower(trim(cast(reason_code as varchar))) as reason_code,
    cast(refunded_at as timestamp) as refunded_at
from source
