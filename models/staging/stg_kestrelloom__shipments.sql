with source as (
    select * from {{ ref('shipments') }}
)

select
    cast(shipment_id as varchar) as shipment_id,
    cast(order_id as varchar) as order_id,
    lower(trim(cast(carrier as varchar))) as carrier,
    cast(promised_ship_by as timestamp) as promised_ship_by,
    cast(shipped_at as timestamp) as shipped_at,
    cast(nullif(trim(cast(delivered_at as varchar)), '') as timestamp) as delivered_at,
    cast(is_late as boolean) as is_late
from source
