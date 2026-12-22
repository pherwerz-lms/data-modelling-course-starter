{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key='order_line_key',
    on_schema_change='append_new_columns'
) }}

select
    {{ make_key(['priced.order_id', 'priced.line_number']) }} as order_line_key,
    customers.customer_key,
    {{ make_key(['priced.product_id']) }} as product_key,
    case when priced.rider_id is not null then {{ make_key(['priced.rider_id']) }} end as rider_key,
    priced.order_date,
    priced.order_id,
    priced.line_number,
    priced.order_status,
    priced.ordered_at,
    priced.quantity,
    priced.unit_price,
    priced.discount_amount,
    priced.net_amount
from {{ ref('int_order_lines_priced') }} as priced
left join {{ ref('dim_customer') }} as customers
    on priced.customer_id = customers.customer_id
    and priced.ordered_at >= customers.valid_from
    and (priced.ordered_at < customers.valid_to or customers.valid_to is null)

{% if is_incremental() %}
-- The newest day is loaded again, because it may not have been complete.
where priced.order_date >= (select max(order_date) from {{ this }})
{% endif %}
