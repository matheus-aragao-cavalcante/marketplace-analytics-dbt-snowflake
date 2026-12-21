-- Invariant: SCD2 seller tier intervals must be strictly ordered (valid_from < valid_to)
-- and non-overlapping per seller.
with intervals as (
    select * from {{ ref('int_seller_tier_history') }}
),

bad_bounds as (
    select
        seller_id,
        valid_from,
        valid_to,
        'invalid_bounds' as issue
    from intervals
    where valid_from >= valid_to
),

overlapping_ranges as (
    select
        a.seller_id,
        a.valid_from,
        a.valid_to,
        'overlapping_window' as issue
    from intervals as a
    inner join intervals as b
        on a.seller_id = b.seller_id
       and a.valid_from < b.valid_to
       and b.valid_from < a.valid_to
       and a.valid_from <> b.valid_from
)

select * from bad_bounds
union all
select * from overlapping_ranges
