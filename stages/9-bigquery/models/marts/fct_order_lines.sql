select
    {{ make_key(['order_id', 'line_number']) }} as order_line_key,
    {{ make_key(['customer_id']) }} as customer_key,
    {{ make_key(['product_id']) }} as product_key,
    case when rider_id is not null then {{ make_key(['rider_id']) }} end as rider_key,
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
