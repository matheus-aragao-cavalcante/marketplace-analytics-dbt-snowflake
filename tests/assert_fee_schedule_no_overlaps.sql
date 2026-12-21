-- Invariant: Effective-dated fee schedule intervals must never overlap within a category
-- so range joins on order_date never fan out order items.
with fees as (
    select * from {{ ref('stg_kestrelloom__fee_schedule') }}
)

select
    a.category,
    a.fee_schedule_id as schedule_a,
    b.fee_schedule_id as schedule_b
from fees as a
inner join fees as b
    on a.category = b.category
   and a.fee_schedule_id < b.fee_schedule_id
   and a.effective_from <= b.effective_to
   and b.effective_from <= a.effective_to
