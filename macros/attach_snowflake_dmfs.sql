{% macro attach_snowflake_dmfs(schedule='60 MINUTE', dry_run=false) %}
{#
    Attaches Snowflake system Data Metric Functions (NULL_COUNT, DUPLICATE_COUNT,
    and FRESHNESS) to Kestrelloom raw landing tables on Snowflake targets.
    Executes as a safe no-op on DuckDB and other non-Snowflake targets.

    Usage:
      dbt run-operation attach_snowflake_dmfs --profiles-dir . --target snowflake
      dbt run-operation attach_snowflake_dmfs --profiles-dir . --target snowflake --args '{schedule: "60 MINUTE", dry_run: true}'
#}
{% if target.type != 'snowflake' %}
    {{ log("Skipping Snowflake Data Metric Functions on non-Snowflake target (" ~ target.type ~ ").", info=True) }}
    {{ return('') }}
{% endif %}

{% set db = target.database %}
{% set raw_schema = target.schema ~ '_raw' %}

{% set table_checks = [
    {'table': 'sellers', 'pk': 'seller_id', 'ts': 'tier_updated_at'},
    {'table': 'buyers', 'pk': 'buyer_id', 'ts': 'created_at'},
    {'table': 'orders', 'pk': 'order_id', 'ts': 'order_created_at'},
    {'table': 'order_items', 'pk': 'order_item_id', 'ts': none},
    {'table': 'payments', 'pk': 'payment_id', 'ts': 'processed_at'},
    {'table': 'refunds', 'pk': 'refund_id', 'ts': 'refunded_at'},
    {'table': 'shipments', 'pk': 'shipment_id', 'ts': 'shipped_at'}
] %}

{% for item in table_checks %}
    {% set fqn = db ~ '.' ~ raw_schema ~ '.' ~ item['table'] %}
    {% set stmts = [
        "ALTER TABLE " ~ fqn ~ " SET DATA_METRIC_SCHEDULE = '" ~ schedule ~ "';",
        "ALTER TABLE " ~ fqn ~ " ADD DATA METRIC FUNCTION SNOWFLAKE.CORE.NULL_COUNT ON (" ~ item['pk'] ~ ");",
        "ALTER TABLE " ~ fqn ~ " ADD DATA METRIC FUNCTION SNOWFLAKE.CORE.DUPLICATE_COUNT ON (" ~ item['pk'] ~ ");"
    ] %}
    {% if item['ts'] is not none %}
        {% do stmts.append("ALTER TABLE " ~ fqn ~ " ADD DATA METRIC FUNCTION SNOWFLAKE.CORE.FRESHNESS ON (" ~ item['ts'] ~ ");") %}
    {% endif %}

    {% for stmt in stmts %}
        {{ log(stmt, info=True) }}
        {% if not dry_run %}
            {% do run_query(stmt) %}
        {% endif %}
    {% endfor %}
{% endfor %}

{{ log("Snowflake DMF attachment complete (dry_run=" ~ dry_run ~ ").", info=True) }}
{% endmacro %}
