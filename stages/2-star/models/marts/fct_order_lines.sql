select
    md5(lines.order_id || '|' || lines.line_number) as order_line_key,
    md5(orders.customer_id) as customer_key,
    md5(lines.product_id) as product_key,
    md5(orders.rider_id) as rider_key,
    cast(orders.ordered_at as date) as order_date,
    lines.order_id,
    lines.line_number,
    orders.order_status,
    orders.ordered_at,
    lines.quantity,
    lines.unit_price,
    lines.discount_amount,
    lines.quantity * lines.unit_price - lines.discount_amount as net_amount
from {{ ref('stg_order_lines') }} as lines
inner join {{ ref('stg_orders') }} as orders
    on lines.order_id = orders.order_id
