{% macro add_days(date_expr, n) %}
    {{ return(adapter.dispatch('add_days', 'marketplace_analytics')(date_expr, n)) }}
{% endmacro %}

{% macro duckdb__add_days(date_expr, n) %}
    cast({{ date_expr }} + cast({{ n }} as integer) as date)
{% endmacro %}

{% macro snowflake__add_days(date_expr, n) %}
    cast(dateadd('day', {{ n }}, {{ date_expr }}) as date)
{% endmacro %}

{% macro default__add_days(date_expr, n) %}
    cast(dateadd('day', {{ n }}, {{ date_expr }}) as date)
{% endmacro %}


{% macro add_months(date_expr, n) %}
    {{ return(adapter.dispatch('add_months', 'marketplace_analytics')(date_expr, n)) }}
{% endmacro %}

{% macro duckdb__add_months(date_expr, n) %}
    cast({{ date_expr }} + to_months(cast({{ n }} as integer)) as date)
{% endmacro %}

{% macro snowflake__add_months(date_expr, n) %}
    cast(dateadd('month', {{ n }}, {{ date_expr }}) as date)
{% endmacro %}

{% macro default__add_months(date_expr, n) %}
    cast(dateadd('month', {{ n }}, {{ date_expr }}) as date)
{% endmacro %}


{% macro months_between(start_date, end_date) %}
    cast(
        (extract(year from {{ end_date }}) - extract(year from {{ start_date }})) * 12
        + (extract(month from {{ end_date }}) - extract(month from {{ start_date }}))
        as integer
    )
{% endmacro %}


{% macro cents_to_usd(cents_expr) %}
    cast(round(cast({{ cents_expr }} as decimal(18, 2)) / 100.0, 2) as decimal(18, 2))
{% endmacro %}


{% macro safe_divide(numerator, denominator, scale=4) %}
    case
        when {{ denominator }} is null or {{ denominator }} = 0 then cast(null as decimal(10, {{ scale }}))
        else cast(
            round(
                cast({{ numerator }} as decimal(18, 6)) / cast({{ denominator }} as decimal(18, 6)),
                {{ scale }}
            )
            as decimal(10, {{ scale }})
        )
    end
{% endmacro %}
