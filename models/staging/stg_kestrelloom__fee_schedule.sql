with source as (
    select * from {{ ref('fee_schedule') }}
)

select
    cast(fee_schedule_id as varchar) as fee_schedule_id,
    lower(trim(cast(category as varchar))) as category,
    cast(take_rate as decimal(6, 4)) as take_rate,
    cast(effective_from as date) as effective_from,
    coalesce(
        cast(nullif(trim(cast(effective_to as varchar)), '') as date),
        cast('2099-12-31' as date)
    ) as effective_to,
    case
        when nullif(trim(cast(effective_to as varchar)), '') is null then true
        else false
    end as is_current_schedule
from source
