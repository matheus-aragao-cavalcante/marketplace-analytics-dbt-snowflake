with snapshot_rows as (
    select
        cast(seller_id as varchar) as seller_id,
        lower(trim(cast(current_tier as varchar))) as seller_tier,
        cast(dbt_valid_from as timestamp) as valid_from,
        'snapshot' as source_origin
    from {{ ref('snap_seller_tiers') }}
),

snapshot_bounds as (
    select
        seller_id,
        min(valid_from) as min_snapshot_valid_from
    from snapshot_rows
    group by seller_id
),

historical_rows as (
    select
        h.seller_id,
        h.tier as seller_tier,
        h.effective_at as valid_from,
        'historical_log' as source_origin
    from {{ ref('stg_kestrelloom__seller_tier_changes') }} as h
    left join snapshot_bounds as sb
        on h.seller_id = sb.seller_id
    where sb.min_snapshot_valid_from is null
       or h.effective_at < sb.min_snapshot_valid_from
),

combined as (
    select seller_id, seller_tier, valid_from, source_origin from historical_rows
    union all
    select seller_id, seller_tier, valid_from, source_origin from snapshot_rows
),

sequenced as (
    select
        seller_id,
        seller_tier,
        valid_from,
        coalesce(
            lead(valid_from) over (partition by seller_id order by valid_from),
            cast('9999-12-31 00:00:00' as timestamp)
        ) as valid_to,
        source_origin
    from combined
)

select
    seller_id,
    seller_tier,
    valid_from,
    valid_to,
    case
        when valid_to = cast('9999-12-31 00:00:00' as timestamp) then true
        else false
    end as is_current_tier,
    source_origin
from sequenced
