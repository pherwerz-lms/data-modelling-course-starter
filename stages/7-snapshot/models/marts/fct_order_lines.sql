{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key='order_line_key',
    on_schema_change='append_new_columns'
) }}

select
    md5(order_id || '|' || line_number) as order_line_key,
    md5(customer_id) as customer_key,
    md5(product_id) as product_key,
    md5(rider_id) as rider_key,
    order_date,
    order_id,
    line_number,
    order_status,
    ordered_at,
    quantity,
    unit_price,
    discount_amount,
    net_amount
from {{ ref('int_order_lines_priced') }}

{% if is_incremental() %}
-- The newest day is loaded again, because it may not have been complete.
where order_date >= (select max(order_date) from {{ this }})
{% endif %}
