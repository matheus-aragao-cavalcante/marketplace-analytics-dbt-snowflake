with orders as (
    select
        buyer_id,
        first_order_month as cohort_month,
        order_month as activity_month,
        gmv_cents
    from {{ ref('fct_orders') }}
),

cohort_sizes as (
    select
        cohort_month,
        cast(count(distinct buyer_id) as bigint) as cohort_buyers
    from orders
    group by cohort_month
),

observed_months as (
    select distinct activity_month
    from orders
),

cohort_grid as (
    select
        cs.cohort_month,
        om.activity_month,
        {{ months_between('cs.cohort_month', 'om.activity_month') }} as months_since_first_order,
        cs.cohort_buyers
    from cohort_sizes as cs
    inner join observed_months as om
        on om.activity_month >= cs.cohort_month
),

cohort_activity as (
    select
        cohort_month,
        activity_month,
        cast(count(distinct buyer_id) as bigint) as retained_buyers,
        cast(sum(gmv_cents) as bigint) as cohort_gmv_cents
    from orders
    group by cohort_month, activity_month
),

combined as (
    select
        g.cohort_month,
        g.months_since_first_order,
        g.cohort_buyers,
        cast(coalesce(a.retained_buyers, 0) as bigint) as retained_buyers,
        cast(coalesce(a.cohort_gmv_cents, 0) as bigint) as cohort_gmv_cents
    from cohort_grid as g
    left join cohort_activity as a
        on g.cohort_month = a.cohort_month
       and g.activity_month = a.activity_month
),

cumulative as (
    select
        cohort_month,
        months_since_first_order,
        cohort_buyers,
        retained_buyers,
        cohort_gmv_cents,
        cast(
            sum(cohort_gmv_cents) over (
                partition by cohort_month
                order by months_since_first_order
                rows between unbounded preceding and current row
            )
            as bigint
        ) as cumulative_gmv_cents
    from combined
)

select
    cast(cohort_month as date) as cohort_month,
    cast(months_since_first_order as integer) as months_since_first_order,
    cast(cohort_buyers as bigint) as cohort_buyers,
    cast(retained_buyers as bigint) as retained_buyers,
    {{ safe_divide('retained_buyers', 'cohort_buyers', 4) }} as retention_rate,
    {{ cents_to_usd('cohort_gmv_cents') }} as cohort_gmv_usd,
    {{ cents_to_usd('cumulative_gmv_cents') }} as cumulative_gmv_usd,
    cast(
        round(
            cast(cumulative_gmv_cents as decimal(18, 4)) / (100.0 * cast(cohort_buyers as decimal(18, 4))),
            2
        )
        as decimal(18, 2)
    ) as cumulative_gmv_per_buyer_usd
from cumulative
